# 导入我们之前写好的三大核心引擎
from core.generator import RubricGenerator
from core.parser import read_word_content
from core.grader import GraderAgent


def run_smart_grading_pipeline():
    print("🚀 欢迎使用 EduFlow 智能批改流水线 (HITL版)\n" + "=" * 50)

    # ⚠️ 填入你的大模型 API Key
    API_KEY = "sk-xxxxxxxxxxxxxxxx"

    # 初始化大脑双引擎
    generator_agent = RubricGenerator(api_key=API_KEY)
    grader_agent = GraderAgent(api_key=API_KEY)

    # ==========================================
    # 阶段 1：出题与标准生成 (AI 预演)
    # ==========================================
    print("\n[阶段 1] 正在生成基准真相...")
    question = "简述面向对象编程中的多态概念。"

    # AI 自动生成答案和细则
    ai_draft = generator_agent.generate(question)
    draft_answer = ai_draft.get("standard_answer", "")
    draft_rubric = ai_draft.get("rubric", "")

    print("🤖 AI 建议的【标准答案】：\n", draft_answer)
    print("\n🤖 AI 建议的【评分细则】：\n", draft_rubric)

    # ==========================================
    # 阶段 2：人为审计 (Human-in-the-Loop)
    # ==========================================
    print("\n[阶段 2] 进入人工审计环节 (Human-in-the-loop)...")
    # 模拟老师在网页文本框里进行了修改和确认
    # 假设老师觉得 AI 写的挺好，但在细则里加了一条“如果没有举例，扣 2 分”
    audited_answer = draft_answer
    audited_rubric = draft_rubric + "\n【人工补充】：如果没有结合具体的 Python 代码举例，扣 2 分。"

    print("✅ 老师已确认并锁定最终评判标准！\n")

    # ==========================================
    # 阶段 3：文档解析 (提取学生作业)
    # ==========================================
    print("[阶段 3] 正在解析学生 Word 文档...")
    # 这里用到了我们写的 parser.py (底层是 python-docx)
    student_file = "data/homeworks/12345_安凯鑫_第一次作业.docx"  # 请确保有这个文件

    student_text = read_word_content(student_file)
    if not student_text:
        print("❌ 解析失败，流水线终止。")
        return

    print(f"📄 成功提取作业文本，共 {len(student_text)} 字。")

    # ==========================================
    # 阶段 4：执行智能批改 (AI 审判)
    # ==========================================
    print("\n[阶段 4] 正在执行严格批改...\n" + "=" * 50)
    # 拿着【审计后的标准】去对比【解析出的学生文本】
    final_result = grader_agent.grade(
        student_answer=student_text,
        standard_answer=audited_answer,
        rubric=audited_rubric
    )

    # 结构化输出最终结果
    print(f"🏆 最终得分: {final_result.get('score')} 分")
    print(f"📝 致学生的评语: {final_result.get('comment')}")
    print(f"🔍 扣分内部依据: {final_result.get('reason')}")


if __name__ == "__main__":
    run_smart_grading_pipeline()