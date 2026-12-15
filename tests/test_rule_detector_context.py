"""第一轮修改：编号类数字不应被当成手机号。"""
from app.detectors.rule_detector import RuleDetector


def test_course_number_not_phone() -> None:
    detector = RuleDetector()
    text = "课程编号 13800138000，参加培训的是刘洋，他的邮箱是 liuyang@test.cn。"
    phones = [c for c in detector.detect(text) if c.type == "PHONE"]
    assert not phones
    # 同一段里正常手机号仍应检出
    text2 = "联系电话 13800138000，课程编号 20240001。"
    phones2 = [c for c in detector.detect(text2) if c.type == "PHONE"]
    assert len(phones2) == 1
