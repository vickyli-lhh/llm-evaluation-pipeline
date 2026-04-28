!pip uninstall -y openai -q
!pip install openai==0.28 pandas openpyxl

from google.colab import files
import pandas as pd
import openai
import re
import io

uploaded = files.upload()
filename = list(uploaded.keys())[0]
df = pd.read_excel(io.BytesIO(uploaded[filename]))

# openai.api_key = ""

gpt_expected_columns = [
    "技術名稱", "智慧財產權及專利", "技術適用產業類別", "技術特性與優勢", "技術描述摘要",
    "技術關鍵字", "目前技術研發之問題", "Technology Roadmap技術發展路徑與潛力",
    "現有其他技術描述、問題及其缺陷", "競爭者分析", "本技術發明之目的及達成功效",
    "技術獨特性", "原因一", "技術有效性", "原因二"
]

gpt_titles = [
    "技術名稱", "智慧財產權及專利", "技術適用產業類別", "技術特性與優勢", "技術描述摘要",
    "技術關鍵字", "目前技術研發之問題", "Technology Roadmap技術發展路徑與潛力",
    "現有其他技術描述、問題及其缺陷", "競爭者分析", "本技術發明之目的及達成功效",
    "技術獨特性", "技術有效性"
]

def split_result_to_columns(text):
    result = {col: "" for col in gpt_expected_columns}
    for i, title in enumerate(gpt_titles):
        start = rf"{i+1}[\.、]?\s*{re.escape(title)}"
        end = rf"{i+2}[\.、]" if i+1 < len(gpt_titles) else "$"
        match = re.search(f"{start}(.*?)(?={end})", text, re.DOTALL)
        if not match:
            continue
        content = match.group(1).strip()

        if title == "技術獨特性":
            result["技術獨特性"], result["原因一"] = extract_option_and_reason(content)
        elif title == "技術有效性":
            result["技術有效性"], result["原因二"] = extract_option_and_reason(content)
        else:
            if title in result:
                result[title] = content
    return result

def extract_option_and_reason(text):
    m = re.match(r"^(1|2|3)[\.、]?\s*([^\n]{0,50})", text.strip())
    if m:
        option = f"{m.group(1)}. {m.group(2).strip()}"
        reason = text.replace(m.group(0), "", 1).strip()
        return option.strip(), reason.strip()
    else:
        return "", text.strip()

def generate_result_from_instruction(prompt):
    response = openai.ChatCompletion.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3
    )
    return response.choices[0].message["content"]

for col in gpt_expected_columns:
    if col in df.columns:
        df[col] = df[col].astype(str)
for i, row in df.iterrows():

    try:
        print(f"處理第 {i+1} 筆中...")
        prompt = row["指令"]
        gpt_reply = generate_result_from_instruction(prompt)
        parsed = split_result_to_columns(gpt_reply)

        for col, val in parsed.items():
            if col in df.columns and col not in ["技術名稱", "技術描述摘要"]:
                df.at[i, col] = str(val)

        print(f"第 {i+1} 筆完成")

    except Exception as e:
        print(f"第 {i+1} 筆錯誤：{e}")

output_filename = "output_with_results.xlsx"
df.to_excel(output_filename, index=False)
print("所有資料處理完畢")
files.download(output_filename)

