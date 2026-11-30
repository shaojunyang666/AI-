import io
import re

p = r"scripts/make_report8.py"
s = io.open(p, encoding="utf-8").read()

# 图号按出现顺序重排：导出=图4，错误=图5，降级=图6
s = s.replace('body("导出页把替换前后的对照放在一起，并给出替换数量、忽略数量和保存的文件名，用户不需要打开文件就能判断结果对不对（图 5）。")',
              'body("导出页把替换前后的对照放在一起，并给出替换数量、忽略数量和保存的文件名，用户不需要打开文件就能判断结果对不对（图 4）。")')
s = s.replace('"图 5 导出结果：占位符替换与前后对照"', '"图 4 导出结果：占位符替换与前后对照"')
s = s.replace('body("图 6 是空输入时的提示。错误显示在当前操作区域，说明原因和下一步，不清空用户已经输入的内容。")',
              'body("图 5 是空输入时的提示。错误显示在当前操作区域，说明原因和下一步，不清空用户已经输入的内容。")')
s = s.replace('"图 6 非法输入时的错误提示"', '"图 5 非法输入时的错误提示"')
s = s.replace('并在页面上方给出黄色提示（图 4）', '并在页面上方给出黄色提示（图 6）')
s = s.replace('"图 4 语义模型不可用时的降级提示（规则模式）"', '"图 6 语义模型不可用时的降级提示（规则模式）"')
s = s.replace('["图 4", "降级提示", "同上（AI_FORCE_DOWN=1 的实例）"],', '["图 6", "降级提示", "同上（AI_FORCE_DOWN=1 的实例）"],')
s = s.replace('["图 5", "导出结果", "同上"],', '["图 4", "导出结果", "同上"],')
s = s.replace('["图 6", "非法输入提示", "同上"],', '["图 5", "非法输入提示", "同上"],')

# 跨页表格重复表头
s = s.replace('''    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]''', '''    trPr = t.rows[0]._tr.get_or_add_trPr()
    trPr.append(t.rows[0]._tr.makeelement(qn("w:tblHeader"), {}))
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]''')

io.open(p, "w", encoding="utf-8").write(s)
print("report8 patched")

# 实验7：表头重复 + 补充逐条样例结果 + 图号引用
p7 = r"scripts/make_report7.py"
s7 = io.open(p7, encoding="utf-8").read()
s7 = s7.replace('''    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]''', '''    trPr = t.rows[0]._tr.get_or_add_trPr()
    trPr.append(t.rows[0]._tr.makeelement(qn("w:tblHeader"), {}))
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]''')
s7 = s7.replace("关闭模型后仍完成检测与导出（见实验 8 图 4）", "关闭模型后仍完成检测与导出（见实验 8 图 6）")

addition = '''
heading("7.5 逐条样例结果", 2)
body("表 7-4 是 v0.2 在 12 条样例上的逐条结果，便于复现和定位问题。TP/FP/FN 按语义类与格式类合并统计。")
rows5 = []
for r in ev2["records"]:
    pred = len(r["predicted"])
    fp = len(r["false_positive"])
    fn = len(r["missed"])
    rows5.append([r["id"], r["category"], pred, r["tp"], fp, fn,
                  f"{r['latency_ms']:.0f}"])
table(["编号", "类别", "候选数", "命中", "误报", "漏检", "耗时(ms)"], rows5,
      widths=[0.7, 1.4, 0.9, 0.8, 0.8, 0.8, 1.0], size=9)
body("可以看出，漏检只出现在 S08 这一条长句上；误报集中在 S09 的“课程编号”，属于规则本身无法区分语义的已知限制。")

'''
s7 = s7.replace('heading("八、两周迭代与下一步（2.6）")', addition + 'heading("八、两周迭代与下一步（2.6）")')
io.open(p7, "w", encoding="utf-8").write(s7)
print("report7 patched")
