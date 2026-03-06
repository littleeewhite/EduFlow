from docx import Document


def read_word_content(file_path):
    """
    文档解析引擎 (Document Parsing Engine)
    作用：将非结构化的 .docx 文件解析为大模型可读的纯文本字符串。
    核心优势：支持段落文本与表格数据的双通道提取，防止关键信息漏读。
    """
    try:
        # 实例化 Document 对象
        doc = Document(file_path)
        content_lines = []

        # ==========================================
        # 通道一：提取所有普通段落文字
        # ==========================================
        for para in doc.paragraphs:
            # 清理首尾空格和无意义的换行
            text = para.text.strip()
            if text:
                content_lines.append(text)

        # ==========================================
        # 通道二：提取表格中的结构化数据 (行业进阶操作)
        # ==========================================
        # 真实的作业中常有填空表、评分表，必须单独遍历
        if doc.tables:
            content_lines.append("\n--- 以下为文档中的表格数据 ---")
            for table in doc.tables:
                for row in table.rows:
                    row_data = []
                    for cell in row.cells:
                        # 把单元格里的文字提取出来，去掉多余换行，防止格式错乱
                        cell_text = cell.text.strip().replace('\n', ' ')
                        if cell_text:
                            row_data.append(cell_text)

                    if row_data:
                        # 用竖线 '|' 将一行的格子拼起来，大模型非常熟悉这种 Markdown 表格感
                        content_lines.append(" | ".join(row_data))
            content_lines.append("------------------------------\n")

        # 将所有内容拼合成一个完整的长字符串返回
        full_text = "\n".join(content_lines)
        return full_text

    except Exception as e:
        print(f"❌ 读取文件失败 [{file_path}]: {e}")
        return None


# --- 单元测试 (独立验证解析模块) ---
if __name__ == "__main__":
    # ⚠️ 请确保你的 data/homeworks/ 目录下有这份文件
    test_file = "../data/作业14/172.17.5.210_作业14 姜政宇 10.docx"

    print(f"📂 正在深度解析文档：{test_file} ...\n")
    content = read_word_content(test_file)

    if content:
        print("✅ 解析成功！提取到的完整内容如下：\n")
        print("=" * 50)
        print(content)
        print("=" * 50)
        print(f"\n📊 统计：共提取了 {len(content)} 个字符。")