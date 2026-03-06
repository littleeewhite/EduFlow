import json
from openai import OpenAI


class GraderAgent:
    def __init__(self, api_key, base_url="https://api.deepseek.com"):
        """
        初始化智能体的大脑
        原理：我们使用行业标准的 OpenAI SDK 格式。现在绝大多数国产大模型（如 DeepSeek, 阿里云, 智谱）
        都兼容这个格式，只需要换一下 api_key 和 base_url 即可无缝切换模型。
        """
        # 实例化客户端，建立与大模型服务器的连接
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url
            # 如果你用的是阿里云百炼，base_url 改为: "https://dashscope.aliyuncs.com/compatible-mode/v1"
        )
        # 指定使用的模型名称 (如果是阿里云，可能是 "qwen-plus" 或 "qwen-max")
        self.model_name = "deepseek-chat"

    def grade(self, student_answer, standard_answer, rubric):
        """
        核心评估逻辑 (The Evaluation Engine)
        """
        # 1. 构建 System Prompt (系统提示词：设定人设和底层规则)
        system_prompt = """
        你是一名严谨的计算机专业大学助教。你的唯一任务是根据【标准答案】和【评分细则】，客观地评估【学生作业】。

        ⚠️ 极其重要的指令 ⚠️：
        你必须、只能返回一个合法的 JSON 对象，绝对不允许包含任何 Markdown 标记（如 ```json ），也不要包含任何解释性的文字。
        JSON 的数据结构必须严格如下：
        {
            "score": 85,            // 必须是 0-100 之间的整数
            "comment": "你的评语",  // 语气要委婉但专业，指出具体失分点
            "reason": "扣分原因"    // 仅供老师参考的内部扣分逻辑简述，仅分析错误题目
        }
        """

        # 2. 构建 User Prompt (用户提示词：注入具体的业务数据)
        user_prompt = f"""
        【标准答案】：
        {standard_answer}

        【评分细则】：
        {rubric}

        【学生作业内容】：
        {student_answer}

        请立即进行批改并返回 JSON 结果。
        """

        try:
            # 3. 发起网络请求，调用大模型
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,  # 核心参数：Temperature (温度)。设为 0.1 代表我们需要模型极度冷静、理智、确定，不要任何发散思维。
                response_format={"type": "json_object"}  # 核心特性：强制模型开启 JSON 模式 (防止幻觉的终极武器)
            )

            # 4. 解析模型的回复
            raw_result = response.choices[0].message.content.strip()

            # 【核心防御机制】：强行剥离可能存在的 Markdown 外衣
            if raw_result.startswith("```json"):
                raw_result = raw_result[7:]
            elif raw_result.startswith("```"):
                raw_result = raw_result[3:]

            if raw_result.endswith("```"):
                raw_result = raw_result[:-3]

            raw_result = raw_result.strip()  # 再次清理前后空格和换行

            # 5. 将干净的字符串反序列化为 Python 字典
            result_dict = json.loads(raw_result)
            return result_dict

        except json.JSONDecodeError:
            print("❌ 严重错误：大模型返回的不是合法的 JSON 格式！发生了幻觉。")
            return {"score": 0, "comment": "AI 格式错误，请人工复核", "reason": "JSON Parse Error"}
        except Exception as e:
            print(f"❌ 网络调用失败：{e}")
            return {"score": 0, "comment": "网络连接异常，请重试", "reason": str(e)}


# --- 单元测试 (Unit Test) ---
# 面试时可以说：我在开发每一个核心模块时，都会编写独立的测试用例，保证模块的高内聚低耦合。
if __name__ == "__main__":
    # ⚠️ 换成你真实的 API KEY
    TEST_API_KEY = ""

    # 实例化我们的批改智能体
    agent = GraderAgent(api_key=TEST_API_KEY)

    # 模拟一份数据测试一下
    stu_ans = "TCP的三次握手就是客户端发一个SYN，服务器回一个ACK，然后客户端再回一个ACK。大概就是这样。"
    std_ans = "1. 客户端发送 SYN 报文；2. 服务器回复 SYN+ACK 报文；3. 客户端回复 ACK 报文。"
    rubric_rule = "满分10分。提到SYN得3分，提到SYN+ACK得4分，提到最后的ACK得3分。表述不严谨酌情扣1-2分。"

    print("⏳ 智能体正在思考中，请稍候...")

    # 执行批改
    result = agent.grade(stu_ans, std_ans, rubric_rule)

    # 打印结构化结果
    print("\n✅ 批改完成！")
    print(f"最终得分: {result.get('score')} 分")
    print(f"学生评语: {result.get('comment')}")
    print(f"给老师的扣分依据: {result.get('reason')}")