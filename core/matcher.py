import pandas as pd
from fuzzywuzzy import process, fuzz
import os
import re  # 👈 必须导入正则库


class StudentMatcher:
    def __init__(self, roster_path):
        print(f"📂 [系统启动] 正在读取花名册：{roster_path} ...")

        # --- 1. 读取 Excel (自适应表头) ---读取真正表头姓名学号 （盲读前五行）
        try:
            df_temp = pd.read_excel(roster_path, engine='openpyxl', header=None, nrows=5)
        except Exception as e:
            raise Exception(f"❌ Excel 读取失败: {e}")

        target_header_row = -1
        for i, row in df_temp.iterrows():
            row_content = " ".join([str(cell) for cell in row.tolist()])
            if "姓名" in row_content or "学生姓名" in row_content:
                target_header_row = i
                break

        if target_header_row == -1:
            raise ValueError("❌ 没找到‘姓名’列！")

        self.datafile = pd.read_excel(roster_path, engine='openpyxl', header=target_header_row)
        self.datafile.columns = self.datafile.columns.astype(str).str.strip()

        if '姓名' in self.datafile.columns:
            name_col = '姓名'
        elif '学生姓名' in self.datafile.columns:
            name_col = '学生姓名'
        else:
            raise KeyError("❌ 找不到姓名列")

        self.students_name = self.datafile[name_col].dropna().astype(str).tolist()
        print(f"✅ [初始化完成] 加载 {len(self.students_name)} 名学生。\n")

    def identify(self, filename):
        """
        核心功能：支持错别字识别
        """
        if not filename: return None, 0

        # --- 第一招：只提取中文 (关键步骤) ---
        # "232301_安凯心_第一次作业.docx" -> 变成了 "安凯心第一次作业"
        # 这一步去掉了所有数字和符号的干扰
        clean_name_chinese = "".join(re.findall(r'[\u4e00-\u9fa5]', filename))

        if not clean_name_chinese:
            # 如果文件名里全是英文数字，就退回到原始文件名
            clean_name_chinese = os.path.splitext(filename)[0]

        # --- 第二招：使用 token_set_ratio 或 partial_ratio ---
        # 这里的关键是：我们允许分数低一点
        best_match, score = process.extractOne(
            clean_name_chinese,
            self.students_name,
            scorer=fuzz.partial_ratio
        )

        # --- 第三招：分级判定逻辑 (核心业务逻辑) ---

        # 情况 A: 完美匹配 (比如 "张三" 在 "张三.docx")
        if score >= 90:
            return best_match, score

        # 情况 B: 疑似错别字 (比如 "安凯心" vs "安凯鑫" -> 66分)
        # 我们把阈值降到 60，但必须确保匹配到了至少 2 个字
        elif score >= 60:
            # 这里可以加个打印，提示用户发生了“容错匹配”
            print(f"⚠️ [疑似错别字] 文件名: {clean_name_chinese} -> 识别为: {best_match} (分值:{score})")
            return best_match, score

        else:
            return None, score


if __name__ == "__main__":
    matcher = StudentMatcher("../data/24工业互联网与大数据应用G5-1班学生成绩登分.xlsx")

    # 测试这个刁钻的例子
    test_file = "232301_彭泽家_第一次作业.docx"
    name, score = matcher.identify(test_file)
    print(f"\n✨ 最终结果：'{test_file}' -> 【{name}】 (分值: {score})")