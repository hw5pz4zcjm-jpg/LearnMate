from app.practice_fixtures import FIXTURES, TEST_VERSION
from app.question_bank import grade_mcq, student_question


def test_choices_keep_their_meaning_and_use_stable_session_order():
    question = FIXTURES["preprocessing"][0]
    first_ids = set()
    for session in map(str, range(32)):
        public = student_question(question, TEST_VERSION, "en", order_seed=session)
        repeated = student_question(question, TEST_VERSION, "en", order_seed=session)
        assert public == repeated
        assert {option.id: option.text for option in public.options} == {
            option.id: option.text.en for option in question.options
        }
        first_ids.add(public.options[0].id)
        for option in public.options:
            assert grade_mcq(question, option.id) == (option.id == question.correct_option)
    assert len(first_ids) == 2
