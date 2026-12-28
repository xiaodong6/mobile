import asyncio
import os
import secrets
import sys
from collections import Counter, defaultdict
from io import BytesIO
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import quote, urlsplit
from uuid import UUID, uuid4

import anyio
import qrcode
from fastapi import APIRouter, Body, Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pwdlib import PasswordHash
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session as OrmSession
from starlette.middleware.sessions import SessionMiddleware

# PyCharm can run this file as a script, with backend/ as its working directory.
if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = "backend"

from .db import ROOT, BankQuestion, Poll, PollRound, Session, Submission, Survey, SurveyQuestion, Vote, database
from .question_files import extract_text, make_word, parse_questions
from .schemas import LoginInput, PollInput, QuestionInput, SubmissionInput, SurveyInput, VoteInput

Db = Annotated[OrmSession, Depends(database)]
PASSWORDS = PasswordHash.recommended()
ADMIN = os.getenv("SURVEY_ADMIN_USERNAME", "admin")
ADMIN_HASH = os.getenv("SURVEY_ADMIN_PASSWORD_HASH", "")
PUBLIC_BASE = os.getenv("SURVEY_PUBLIC_BASE_URL", "").rstrip("/")
SECURE_COOKIE = os.getenv("SURVEY_SECURE_COOKIE") == "1"
SECRET = os.environ.get("SURVEY_SESSION_SECRET") or secrets.token_urlsafe(48)
POLL_COOKIE = "survey_participant"

app = FastAPI(title="问卷工作台 API")
app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET,
    session_cookie="survey_admin",
    same_site="strict",
    https_only=SECURE_COOKIE,
    max_age=8 * 60 * 60,
)


@app.middleware("http")
async def same_origin(request: Request, call_next):
    origin = request.headers.get("origin")
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and origin:
        address = urlsplit(origin)
        if (address.scheme, address.netloc) != (request.url.scheme, request.url.netloc):
            return JSONResponse({"detail": "请求来源与应用地址不一致"}, status_code=403)
    return await call_next(request)


def require_admin(request: Request):
    if request.session.get("admin") != ADMIN:
        raise HTTPException(401, "请先登录")


admin = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])
public = APIRouter(prefix="/api/public")
auth = APIRouter(prefix="/api/admin/auth")


@auth.post("/login")
def login(data: LoginInput, request: Request):
    if not ADMIN_HASH:
        raise HTTPException(503, "管理员账号尚未配置，请先运行本地初始化")
    if data.username != ADMIN or not PASSWORDS.verify(data.password, ADMIN_HASH):
        raise HTTPException(401, "账号或密码有误")
    request.session["admin"] = ADMIN
    return {"username": ADMIN}


@auth.get("/me", dependencies=[Depends(require_admin)])
def me():
    return {"username": ADMIN}


@auth.post("/logout")
def logout(request: Request):
    request.session.clear()
    return {"ok": True}


def found(record, label):
    if record is None:
        raise HTTPException(404, f"{label}不存在")
    return record


def question_json(question):
    result = {
        "id": question.id, "kind": question.kind, "prompt": question.prompt, "options": question.options,
    }
    if isinstance(question, SurveyQuestion):
        result["required"] = question.required
    return result


@admin.get("/question-bank")
def bank(db: Db, q: str = "", kind: Literal["single", "multiple", "text"] | None = None):
    query = select(BankQuestion).order_by(BankQuestion.id)
    if q.strip():
        query = query.where(BankQuestion.prompt.icontains(q.strip(), autoescape=True))
    if kind:
        query = query.where(BankQuestion.kind == kind)
    return [question_json(item) for item in db.scalars(query)]


@admin.post("/question-bank", status_code=201)
def create_question(data: QuestionInput, db: Db):
    record = BankQuestion(**data.model_dump())
    db.add(record)
    db.commit()
    return question_json(record)


@admin.put("/question-bank/{question_id}")
def edit_question(question_id: int, data: QuestionInput, db: Db):
    record = found(db.get(BankQuestion, question_id), "题目")
    for key, value in data.model_dump().items():
        setattr(record, key, value)
    db.commit()
    return question_json(record)


@admin.post("/question-imports/preview")
def preview_import(file: Annotated[UploadFile, File()]):
    name = file.filename or ""
    if Path(name).suffix.lower() not in {".docx", ".pdf"}:
        raise HTTPException(415, "请选择 .docx 或 .pdf 文件")
    content = file.file.read(10 * 1024 * 1024 + 1)
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(413, "单个文件最大 10 MB")
    try:
        text = extract_text(name, content)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(422, "文件无法读取，请检查格式后重新上传") from exc
    if not text.strip():
        raise HTTPException(422, "未提取到文字，请上传文字版 PDF 或 Word 文件")
    items = parse_questions(text)
    if not items:
        raise HTTPException(422, "未识别到题目，请在题干前加上【单选】、【多选】或【简答】")
    if len(items) > 200:
        raise HTTPException(422, "每次最多导入 200 道题")
    return {"items": items}


@admin.post("/question-imports/confirm", status_code=201)
def confirm_import(db: Db, items: Annotated[list[QuestionInput], Body(min_length=1, max_length=200)]):
    records = [BankQuestion(**item.model_dump()) for item in items]
    db.add_all(records)
    db.commit()
    return {"count": len(records)}


def word_response(questions, filename):
    return Response(
        make_word(questions),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )


@admin.get("/question-files/template")
def template():
    samples = [
        QuestionInput(kind="single", prompt="你通常在哪个时段去食堂？", options=["午餐", "晚餐"]),
        QuestionInput(kind="multiple", prompt="你希望改善哪些方面？", options=["排队时间", "菜品种类", "座位数量"]),
        QuestionInput(kind="text", prompt="你还有哪些建议？"),
    ]
    return word_response(samples, "问卷题库导入模板.docx")


@admin.post("/question-files/export")
def export_bank(db: Db, ids: Annotated[list[int] | None, Body()] = None):
    query = select(BankQuestion).order_by(BankQuestion.id)
    if ids is not None:
        query = query.where(BankQuestion.id.in_(ids))
    return word_response(list(db.scalars(query)), "问卷题库.docx")


def questions_for(db, survey_id):
    return list(db.scalars(
        select(SurveyQuestion).where(SurveyQuestion.survey_id == survey_id).order_by(SurveyQuestion.position)
    ))


def survey_json(survey, questions=None):
    result = {
        "id": survey.id, "code": survey.code, "title": survey.title, "description": survey.description,
        "status": survey.status, "created_at": survey.created_at,
    }
    if questions is not None:
        result["questions"] = [question_json(question) for question in questions]
    return result


@admin.get("/surveys")
def surveys(db: Db):
    query = select(Survey, func.count(Submission.id)).outerjoin(Submission).group_by(Survey.id).order_by(Survey.id.desc())
    return [{**survey_json(survey), "responses": count} for survey, count in db.execute(query)]


def save_questions(db, survey, data):
    db.execute(delete(SurveyQuestion).where(SurveyQuestion.survey_id == survey.id))
    db.add_all(
        SurveyQuestion(survey_id=survey.id, position=index, **question.model_dump())
        for index, question in enumerate(data.questions)
    )


@admin.post("/surveys", status_code=201)
def create_survey(data: SurveyInput, db: Db):
    survey = Survey(code=secrets.token_urlsafe(9), title=data.title, description=data.description, status="draft")
    db.add(survey)
    db.flush()
    save_questions(db, survey, data)
    db.commit()
    return survey_json(survey, questions_for(db, survey.id))


@admin.get("/surveys/{survey_id}")
def get_survey(survey_id: int, db: Db):
    survey = found(db.get(Survey, survey_id), "问卷")
    return survey_json(survey, questions_for(db, survey_id))


def locked_survey(db, survey_id):
    return found(db.scalar(select(Survey).where(Survey.id == survey_id).with_for_update()), "问卷")


@admin.put("/surveys/{survey_id}")
def edit_survey(survey_id: int, data: SurveyInput, db: Db):
    survey = locked_survey(db, survey_id)
    if survey.status != "draft":
        raise HTTPException(409, "只有草稿可以修改")
    survey.title, survey.description = data.title, data.description
    save_questions(db, survey, data)
    db.commit()
    return survey_json(survey, questions_for(db, survey_id))


@admin.post("/surveys/{survey_id}/{action}")
def survey_transition(survey_id: int, action: Literal["publish", "close"], db: Db):
    survey = locked_survey(db, survey_id)
    if action == "publish" and survey.status == "draft":
        if not questions_for(db, survey_id):
            raise HTTPException(422, "发布前请至少添加一道题")
        survey.status = "open"
    elif action == "close" and survey.status == "open":
        survey.status = "closed"
    else:
        raise HTTPException(409, "当前状态无法执行此操作")
    db.commit()
    return survey_json(survey)


def normalized_answers(questions, submitted):
    if set(submitted) - {question.id for question in questions}:
        raise HTTPException(422, "答卷含有不属于本问卷的题目")
    answers = {}
    for index, question in enumerate(questions, start=1):
        answer = submitted.get(question.id)
        if isinstance(answer, str):
            answer = answer.strip()
        if answer is None or answer == [] or answer == "":
            if question.required:
                raise HTTPException(422, f"第 {index} 题为必答题")
            continue
        if question.kind == "text":
            if not isinstance(answer, str) or len(answer) > 3000:
                raise HTTPException(422, f"第 {index} 题的文字答案最多 3000 字")
        elif (
            not isinstance(answer, list)
            or len(answer) != len(set(answer))
            or (question.kind == "single" and len(answer) != 1)
            or any(value < 0 or value >= len(question.options) for value in answer)
        ):
            raise HTTPException(422, f"第 {index} 题包含无效选项")
        answers[str(question.id)] = answer
    return answers


@public.get("/surveys/{code}")
def mobile_survey(code: str, db: Db):
    survey = found(db.scalar(select(Survey).where(Survey.code == code, Survey.status != "draft")), "问卷")
    return survey_json(survey, questions_for(db, survey.id) if survey.status == "open" else [])


@public.post("/surveys/{code}/submissions", status_code=201)
def submit_survey(code: str, data: SubmissionInput, db: Db):
    survey = found(
        db.scalar(select(Survey).where(Survey.code == code, Survey.status != "draft").with_for_update()), "问卷"
    )
    key = str(data.key)
    existing = db.scalar(select(Submission).where(Submission.survey_id == survey.id, Submission.submission_key == key))
    if existing:
        return {"id": existing.id, "accepted": True}
    if survey.status != "open":
        raise HTTPException(409, "问卷已结束收集")
    answers = normalized_answers(questions_for(db, survey.id), data.answers)
    record = Submission(survey_id=survey.id, submission_key=key, answers=answers)
    db.add(record)
    db.commit()
    return {"id": record.id, "accepted": True}


@admin.get("/surveys/{survey_id}/results")
def survey_results(survey_id: int, db: Db):
    survey = found(db.get(Survey, survey_id), "问卷")
    questions = questions_for(db, survey_id)
    submissions = list(db.scalars(
        select(Submission).where(Submission.survey_id == survey_id).order_by(Submission.id.desc())
    ))
    values = defaultdict(list)
    for submission in submissions:
        for question_id, answer in submission.answers.items():
            values[question_id].append(answer)
    statistics = []
    for question in questions:
        answers = values[str(question.id)]
        total = len(answers)
        row = {**question_json(question), "answered": total}
        if question.kind == "text":
            row["texts"] = answers
        else:
            count = Counter(option for answer in answers for option in answer)
            row["distribution"] = [
                {"label": label, "count": count[index], "percentage": round(100 * count[index] / total, 1) if total else None}
                for index, label in enumerate(question.options)
            ]
        statistics.append(row)
    return {
        "survey": survey_json(survey), "total": len(submissions), "statistics": statistics,
        "submissions": [
            {"id": item.id, "created_at": item.created_at, "answers": item.answers} for item in submissions
        ],
    }


class PollEvents:
    def __init__(self):
        self.listeners = defaultdict(set)

    async def notify(self, code, topic):
        for queue, admin_view in self.listeners.get(code, ()):
            if (topic == "round" or admin_view) and not queue.full():
                queue.put_nowait(topic)

    async def stream(self, code, admin_view):
        queue = asyncio.Queue(maxsize=1)
        subscriber = (queue, admin_view)
        self.listeners[code].add(subscriber)
        try:
            yield "event: ready\ndata: {}\n\n"
            while True:
                try:
                    topic = await asyncio.wait_for(queue.get(), timeout=15)
                except TimeoutError:
                    yield ": heartbeat\n\n"
                else:
                    yield f"event: {topic}\ndata: {{}}\n\n"
        finally:
            self.listeners[code].discard(subscriber)
            if not self.listeners[code]:
                self.listeners.pop(code, None)


events = PollEvents()


def current_round(db, poll):
    return db.scalar(select(PollRound).where(PollRound.poll_id == poll.id, PollRound.position == poll.current_position))


def poll_json(db, poll, participant=None, admin_view=False):
    round_ = current_round(db, poll)
    question = db.get(SurveyQuestion, round_.question_id)
    rounds = list(db.scalars(select(PollRound).where(PollRound.poll_id == poll.id).order_by(PollRound.position)))
    result = {
        "id": poll.id, "code": poll.code, "title": poll.title, "status": poll.status,
        "position": poll.current_position + 1, "round_count": len(rounds), "revealed": poll.revealed,
    }
    if admin_view:
        counts = dict(db.execute(
            select(Vote.option, func.count()).where(Vote.round_id == round_.id).group_by(Vote.option)
        ).all())
        result["total"] = sum(counts.values())
        result["distribution"] = (
            [{"label": label, "count": counts.get(index, 0)} for index, label in enumerate(question.options)]
            if poll.revealed else []
        )
        result["rounds"] = [
            {"id": item.id, "prompt": db.get(SurveyQuestion, item.question_id).prompt} for item in rounds
        ]
    if admin_view or poll.status in {"open", "closed"}:
        result["question"] = {"round_id": round_.id, "prompt": question.prompt, "options": question.options}
        if participant:
            result["selected"] = db.scalar(
                select(Vote.option).where(Vote.round_id == round_.id, Vote.participant == participant)
            )
    return result


@admin.get("/polls")
def polls(db: Db):
    entries = db.scalars(select(Poll).order_by(Poll.id.desc()))
    return [
        {"id": item.id, "title": item.title, "code": item.code, "status": item.status, "created_at": item.created_at}
        for item in entries
    ]


@admin.post("/polls", status_code=201)
def create_poll(data: PollInput, db: Db):
    survey = found(db.get(Survey, data.survey_id), "问卷")
    available = {question.id for question in questions_for(db, survey.id) if question.kind == "single"}
    if survey.status == "draft" or len(data.question_ids) != len(set(data.question_ids)) or not set(data.question_ids) <= available:
        raise HTTPException(422, "请选择已发布问卷中互不重复的单选题")
    poll = Poll(
        title=data.title, survey_id=survey.id, code=secrets.token_urlsafe(9), current_position=0,
        status="waiting", revealed=False,
    )
    db.add(poll)
    db.flush()
    db.add_all(
        PollRound(poll_id=poll.id, question_id=question_id, position=index)
        for index, question_id in enumerate(data.question_ids)
    )
    db.commit()
    return poll_json(db, poll, admin_view=True)


@admin.get("/polls/{poll_id}")
def admin_poll(poll_id: int, db: Db):
    return poll_json(db, found(db.get(Poll, poll_id), "活动"), admin_view=True)


@admin.post("/polls/{poll_id}/actions/{action}")
def poll_action(poll_id: int, action: Literal["open", "reveal", "close", "next", "finish"], db: Db):
    poll = found(db.scalar(select(Poll).where(Poll.id == poll_id).with_for_update()), "活动")
    if action == "open" and poll.status == "waiting":
        poll.status = "open"
    elif action == "reveal" and poll.status in {"open", "closed"}:
        poll.revealed = True
    elif action == "close" and poll.status == "open":
        poll.status = "closed"
    elif action == "next" and poll.status == "closed":
        next_round = db.scalar(select(PollRound).where(
            PollRound.poll_id == poll.id, PollRound.position == poll.current_position + 1,
        ))
        if not next_round:
            raise HTTPException(409, "已是最后一轮")
        poll.current_position += 1
        poll.status, poll.revealed = "waiting", False
    elif action == "finish" and poll.status in {"waiting", "closed"}:
        poll.status = "finished"
    else:
        raise HTTPException(409, "当前轮次无法执行此操作")
    db.commit()
    anyio.from_thread.run(events.notify, poll.code, "round")
    return poll_json(db, poll, admin_view=True)


def participant_id(request):
    try:
        return str(UUID(request.cookies.get(POLL_COOKIE, "")))
    except ValueError:
        return None


@public.get("/polls/{code}")
def mobile_poll(code: str, db: Db, request: Request, response: Response):
    poll = found(db.scalar(select(Poll).where(Poll.code == code)), "活动")
    participant = participant_id(request)
    if not participant:
        participant = str(uuid4())
        response.set_cookie(POLL_COOKIE, participant, max_age=30 * 86400, httponly=True, samesite="strict", secure=SECURE_COOKIE)
    response.headers["Cache-Control"] = "no-store"
    return poll_json(db, poll, participant)


@public.post("/polls/{code}/votes", status_code=201)
def cast_vote(code: str, data: VoteInput, request: Request, db: Db):
    participant = participant_id(request)
    if not participant:
        raise HTTPException(409, "请刷新活动页面后投票")
    poll = found(db.scalar(select(Poll).where(Poll.code == code).with_for_update()), "活动")
    round_ = current_round(db, poll)
    if data.round_id != round_.id:
        raise HTTPException(409, "活动已切换到新一轮")
    existing = db.scalar(select(Vote).where(Vote.round_id == round_.id, Vote.participant == participant))
    if existing:
        return {"selected": existing.option}
    if poll.status != "open":
        raise HTTPException(409, "本轮投票尚未开始或已结束")
    question = db.get(SurveyQuestion, round_.question_id)
    if not 0 <= data.option < len(question.options):
        raise HTTPException(422, "请选择有效选项")
    db.add(Vote(round_id=round_.id, participant=participant, option=data.option))
    db.commit()
    anyio.from_thread.run(events.notify, poll.code, "votes")
    return {"selected": data.option}


def event_response(code, admin_view):
    return StreamingResponse(
        events.stream(code, admin_view), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@admin.get("/polls/{poll_id}/events")
def admin_events(poll_id: int):
    with Session() as db:
        poll = found(db.get(Poll, poll_id), "活动")
        return event_response(poll.code, True)


@public.get("/polls/{code}/events")
def mobile_events(code: str):
    with Session() as db:
        found(db.scalar(select(Poll).where(Poll.code == code)), "活动")
    return event_response(code, False)


def share_link(request, path):
    return f"{PUBLIC_BASE or str(request.base_url).rstrip('/')}{path}"


@admin.get("/share/{kind}/{code}")
def share_info(kind: Literal["survey", "poll"], code: str, request: Request, db: Db):
    entity, prefix = (Survey, "s") if kind == "survey" else (Poll, "live")
    record = found(db.scalar(select(entity).where(entity.code == code)), "分享对象")
    if isinstance(record, Survey) and record.status == "draft":
        raise HTTPException(409, "请先发布问卷")
    return {"url": share_link(request, f"/{prefix}/{code}"), "qr": f"/api/admin/share/{kind}/{code}/qr"}


@admin.get("/share/{kind}/{code}/qr")
def share_qr(kind: Literal["survey", "poll"], code: str, request: Request, db: Db):
    url = share_info(kind, code, request, db)["url"]
    code_image = qrcode.QRCode(box_size=8, border=4)
    code_image.add_data(url)
    image = code_image.make_image(fill_color="#172c29", back_color="#fff")
    output = BytesIO()
    image.save(output, format="PNG")
    return Response(output.getvalue(), media_type="image/png", headers={"Cache-Control": "no-store"})


@app.get("/api/health")
def health():
    with Session() as db:
        db.execute(select(1))
    return {"status": "ok"}


app.include_router(auth)
app.include_router(admin)
app.include_router(public)

DIST = ROOT / "frontend" / "dist"
if (DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")


@app.get("/{path:path}", include_in_schema=False)
def frontend(path: str):
    if path == "api" or path.startswith("api/"):
        raise HTTPException(404, "接口不存在")
    index = DIST / "index.html"
    if not index.is_file():
        raise HTTPException(503, "请先构建前端")
    return FileResponse(index, headers={"Cache-Control": "no-cache"})


if __name__ == "__main__":
    import argparse

    import uvicorn

    parser = argparse.ArgumentParser(description="启动问卷工作台")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=5091)
    args = parser.parse_args()
    uvicorn.run(app, host=args.host, port=args.port)
