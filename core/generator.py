import json
from openai import OpenAI


class RubricGenerator:
    def __init__(self, api_key, base_url="https://api.deepseek.com"):
        """
        初始化“出题专家”智能体
        这里依然采用标准的 OpenAI SDK 格式
        """
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url
        )
        self.model_name = "deepseek-chat"  # 记得根据你实际申请的模型替换，比如 qwen-max

    def generate(self, question):
        """
        核心生成逻辑：根据题目，反推标准答案和评分细则
        """
        # 1. 专家级 System Prompt (系统提示词)
        system_prompt = """
        你是一位极其严谨的大学计算机系资深教授。
        你的任务是：根据用户提供的【考试题目】，生成一份无懈可击的【标准答案】和高度量化的【评分细则】。

        ⚠️ 核心纪律 ⚠️：
        1. 评分细则必须非常具体，例如：“答出XXX得2分，缺少XXX扣1分”。总分默认为 100 分。
        2. 必须且只能返回一个合法的 JSON 对象。绝不允许输出任何 Markdown 代码块符号（如 ```json）或解释性废话。
        3. JSON 的键名必须严格如下：
        {
            "standard_answer": "你生成的标准答案详细内容",
            "rubric": "你生成的量化评分细则"
        }
        """

        # 2. 极简的 User Prompt
        user_prompt = f"【考试题目】：\n{question}\n\n请立即生成 JSON 格式的答案与细则。"

        try:
            # 3. 呼叫大模型
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                # Temperature 设为 0.3：生成答案需要一点点知识发散能力，但不允许胡编乱造
                temperature=0.3,
                response_format={"type": "json_object"}  # 再次启用强制 JSON 结界
            )

            raw_result = response.choices[0].message.content

            # 4. 解析为 Python 字典
            result_dict = json.loads(raw_result)
            return result_dict

        except json.JSONDecodeError:
            print("❌ 错误：模型没有遵守 JSON 契约。")
            return {"standard_answer": "生成失败", "rubric": "生成失败"}
        except Exception as e:
            print(f"❌ API 调用异常：{e}")
            return {"standard_answer": "API 异常", "rubric": "API 异常"}


# --- 单元测试 (独立验证生成模块) ---
if __name__ == "__main__":
    # ⚠️ 填入你的真实 API KEY
    TEST_API_KEY = ""

    # 1. 唤醒出题专家
    generator = RubricGenerator(api_key=TEST_API_KEY)

    # 2. 老师只输入一句话
    test_question = "请简述面向对象编程(OOP)中的三大特性，并用 Python 举例说明多态的概念。"

    print("⏳ 教授正在奋笔疾书写标准答案，请稍候...\n")

    # 3. 接收生成的基准
    result = generator.generate(test_question)

    print("✅ 【AI 生成的标准答案】:")
    print(result.get("standard_answer"))
    print("\n" + "=" * 40 + "\n")
    print("⚖️ 【AI 生成的评分细则】:")
    print(result.get("rubric"))