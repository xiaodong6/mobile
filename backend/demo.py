"""Add sample questions, surveys and a voting activity to an empty workspace."""
from uuid import uuid4

from sqlalchemy import select

from .db import BankQuestion, Poll, PollRound, Session, Submission, Survey, SurveyQuestion

QUESTIONS = [
    ("single", "你通常在哪个时段去食堂？", ["午餐", "晚餐"]),
    ("single", "你最希望优先改善哪一项？", ["排队时间", "菜品种类", "座位数量"]),
    ("multiple", "你选择用餐地点时看重什么？", ["价格", "口味", "距离", "出餐速度"]),
    ("text", "你还有哪些建议？", []),
    ("single", "你对食堂的整体体验如何？", ["满意", "一般", "希望改进"]),
    ("multiple", "你希望增加哪些餐品？", ["轻食", "地方菜", "素食", "特色小吃"]),
]


def add_demo():
    with Session() as db:
        if db.scalar(select(Survey.id).limit(1)) or db.scalar(select(BankQuestion.id).limit(1)):
            print("已有数据，跳过演示初始化")
            return
        bank = [BankQuestion(kind=kind, prompt=prompt, options=options) for kind, prompt, options in QUESTIONS]
        db.add_all(bank)
        survey = Survey(code="campus-lunch-demo", title="校园食堂满意度调查", description="演示问卷，欢迎试填。后台的初始答卷为示例数据。", status="open")
        draft = Survey(code="campus-event-draft", title="校园活动反馈", description="用于收集活动体验反馈。", status="draft")
        db.add_all([survey, draft])
        db.flush()
        questions = [
            SurveyQuestion(survey_id=survey.id, position=index, kind=item.kind, prompt=item.prompt, options=item.options, required=index < 3)
            for index, item in enumerate(bank[:4])
        ]
        draft_question = SurveyQuestion(survey_id=draft.id, position=0, kind="text", prompt="你最喜欢哪个环节？", options=[], required=False)
        db.add_all([*questions, draft_question])
        db.flush()
        for period, improvement, factors, text in [
            (0, 0, [0, 3], "希望高峰时段多开一个窗口。"),
            (1, 1, [1, 2], "可以增加一些素食。"),
            (0, 0, [0, 1, 3], "可以在取餐区增加指示。"),
            (0, 2, [2], ""),
        ]:
            answers = {str(questions[0].id): [period], str(questions[1].id): [improvement], str(questions[2].id): factors}
            if text:
                answers[str(questions[3].id)] = text
            db.add(Submission(survey_id=survey.id, submission_key=str(uuid4()), answers=answers))
        poll = Poll(code="lunch-poll-demo", title="午餐体验互动投票", survey_id=survey.id, current_position=0, status="waiting", revealed=False)
        db.add(poll)
        db.flush()
        db.add_all(PollRound(poll_id=poll.id, question_id=item.id, position=index) for index, item in enumerate(questions[:2]))
        db.commit()
    print("已创建食堂问卷、示例答卷和两轮投票活动")


if __name__ == "__main__":
    add_demo()
