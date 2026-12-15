# -*- coding: utf-8 -*-
"""构建 Halo 用例表 md+xlsx 与缺陷表 xlsx。数据来自 gen_tables.py。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_tables import C, HEAD, ROOT
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

DT = [["规则","条件：approved","条件：hidden","动作：前台展示","对应用例","实测"],
 ["R1","是","否","展示","TC29","公开评论接口在列，组件计数含该评论"],
 ["R2","否","否","不展示","TC39","公开评论接口不在列"],
 ["R3","是","是","不展示","TC40","公开评论接口不在列"],
 ["R4","否","是","不展示","TC41","公开评论接口不在列（已执行）"]]

BUGS = [
 ["BUG-H01","文章别名（slug）未做唯一性校验，重复slug占用固定链接","严重","高",
  "1.管理员登录控制台；2.新建文章A并发布；3.将文章A别名改为已存在的 hello-halo 并保存；4.访问 /archives/hello-halo 及公开文章列表",
  "系统应校验slug唯一性，拒绝重复别名或自动规范化，避免固定链接冲突",
  "保存成功未拦截（纯控制台UI可复现）；落库两篇文章slug均为hello-halo；前台与公开接口返回文章A，原Hello Halo固定链接被占用，公开列表两条permalink相同",
  "Halo 2.20.18 LTS / H2(MySQL模式) / Windows / 端口8090",
  "evidence/执行记录.md（TC13/TC14）；BUG-H01-UI复现.json（纯UI：改别名保存PUT slug=hello-halo→200未拦截）；BUG-H01-现场.json（slug=hello-halo计数=2、公开列表两条permalink=/archives/hello-halo）；SQL03/SQL16",
  "内容运营固定链接冲突，旧文章外链失效，影响SEO与访问。【定级说明】按影响定严重（外链失效/SEO受损）；纯UI即可触发、概率高，故优先级高",
  "接口层增加slug唯一性校验（保存前查重），冲突时拒绝并提示",
  "重复slug保存被拒绝；改回合法slug后SQL03查slug=test-post-a文章数=1","UI可复现（控制台改重复别名保存200未拦截）；现场已取证（计数=2、permalink冲突2条）并恢复（改回test-post-a后计数=1）；缺陷本身未修复，待官方确认"],
 ["BUG-H02","评论subjectRef缺version被接受落库，导致后台评论列表500","严重","高",
  "1.管理员登录；2.POST ext /comments 创建评论，subjectRef去掉version字段；3.创建成功落库；4.GET console /comments",
  "接口应校验subjectRef.version必填，拒绝非法引用；后台评论列表应正常返回",
  "缺version评论被接受（201）落库；GET console/comments 返回500，服务端日志 IllegalArgumentException: Version must not be blank",
  "Halo 2.20.18 LTS / H2 / Windows / 端口8090",
  "evidence/BUG-H02-server-log.txt；BUG-H02-请求与响应.json（缺version完整请求体+500响应体+清finalizer恢复200）；results-TC16-40.json（TC32/TC33/TC33b）",
  "一条非法评论即可使整个后台评论列表不可用，影响评论审核运营。【定级说明】按影响范围定严重（整列表500阻塞审核运营）；触发条件为接口异常输入（subjectRef缺version），普通UI不触发，触发概率低；严重定级维持（影响范围整列表500阻塞审核运营；触发概率低故P1），不改一般",
  "评论创建接口对subjectRef.group/version/kind/name做必填校验；列表查询对缺失version容错",
  "缺version创建被拒绝；清理脏评论（清comment-protection finalizer后DELETE）后console/comments恢复200","已验证（TC33b清理后200）；缺陷本身未修复，待官方确认"],
 ["BUG-H03","接口创建文章autoGenerate=true且content缺失时PostReconciler.getExcerpt抛NPE并re-enqueue","一般","P2",
  "1.POST /posts 创建文章，excerpt.autoGenerate=true，content仅给raw未给content字段（请求体见BUG-H03-请求与日志.json）；2.观察服务端日志PostReconciler",
  "摘要自动生成应对空内容容错，不应NPE并re-enqueue阻塞该文章发布",
  "日志 NullPointerException: charSequence is null at PostReconciler.getExcerpt:391，并re-enqueue（日志连续14次）；autoGenerate=false时正常",
  "Halo 2.20.18 LTS / H2 / Windows",
  "evidence/BUG-H03-server-log.txt；BUG-H03-请求与日志.json（复现请求体+re-enqueue/NPE各14次）；results-tc42.json（TC42真实执行：创建200→新增NPE/re-enqueue各10次、前台404）",
  "接口路径可复现（TC42）；UI正常创建路径（content由编辑器填充）未触发，影响范围待确认。【定级说明】仅阻塞单篇文章发布、不波及列表/数据一致性，定一般；需接口异常输入、普通UI不触发、概率低，定P2",
  "getExcerpt对content为空时跳过哈希或回退默认摘要","autoGenerate=true+空content不再NPE","TC42已执行（失败→缺陷）；接口路径已复现；UI路径未确认；缺陷本身未修复，待官方确认"],
]
BHEAD = ["缺陷编号","标题","严重程度","优先级","复现步骤","预期结果","实际结果","环境","截图/日志","影响范围","定位建议","验证标准","状态"]

# ---------- 用例表 markdown ----------
md = ["# 01-测试用例表（Halo 博客功能测试）","",
"> 共 42 条（TC01–TC42），覆盖正常/异常/边界/权限/重复/空值/格式/状态流转/判定表/摘要生成。","",
"> 实际结果为自动化执行（Playwright 浏览器自动化 + requests 接口 + H2 SQL）观察；用例设计方法：等价类/边界值/场景法/判定表。复核见复跑验证表。","",
"| " + " | ".join(HEAD) + " |", "|" + "---|"*len(HEAD)]
for r in C:
    md.append("| " + " | ".join(str(x).replace("|","/").replace("\n"," ") for x in r) + " |")
md += ["","## 判定表：评论前台展示规则","",
"业务规则：评论是否在前台展示，由审核状态 approved 与隐藏状态 hidden 共同决定。","",
"| " + " | ".join(DT[0]) + " |", "|" + "---|"*len(DT[0])]
for r in DT[1:]:
    md.append("| " + " | ".join(r) + " |")
md += ["","结论：仅 approved=true 且 hidden=false 的评论前台展示（R1）；其余组合均不展示（R2/R3/R4）。",
"取证：公开评论接口 /apis/api.halo.run/v1alpha1/comments 返回 total=3（仅已审核可见），前台评论组件显示“3 条评论”，与判定表一致。","",
"## 执行统计","",
"- 通过：34 条","- 观察项：3 条（TC22/23/24 边界观察项，待产品确认，单列不计入通过/失败，也不计缺陷）","- 失败：5 条（TC13/TC14→BUG-H01；TC32/TC33→BUG-H02；TC42→BUG-H03）",
"- 缺陷恢复验证：TC33b 清理脏评论后列表恢复 200（通过）","- 阻塞：0 条","- 缺陷合计：2 严重（BUG-H01/H02）+ 1 一般（BUG-H03）= 3 个；3 缺陷均绑定用例（TC13/14→H01，TC32/33→H02，TC42→H03）"]
open(os.path.join(ROOT,"01-测试用例表.md"),"w",encoding="utf-8").write("\n".join(md))

# ---------- 用例表 xlsx ----------
thin = Side(style="thin", color="D0D0D0"); border = Border(left=thin,right=thin,top=thin,bottom=thin)
hfill = PatternFill("solid", fgColor="4472C4"); hfont = Font(color="FFFFFF", bold=True, size=11)
wrap = Alignment(wrap_text=True, vertical="top")
def style_header(ws, ncol):
    for c in range(1, ncol+1):
        cell = ws.cell(1, c); cell.fill=hfill; cell.font=hfont; cell.alignment=Alignment(wrap_text=True,vertical="center",horizontal="center"); cell.border=border
wb = Workbook(); ws = wb.active; ws.title="用例表"
ws.append(HEAD)
for r in C: ws.append(r)
style_header(ws, len(HEAD))
for row in ws.iter_rows(min_row=2):
    for cell in row: cell.alignment=wrap; cell.border=border
for i,w in enumerate([10,14,26,22,34,26,30,8,12,46,12,28],1):
    ws.column_dimensions[chr(64+i)].width=w
ws.freeze_panes="A2"
ws2 = wb.create_sheet("判定表")
for r in DT: ws2.append(r)
style_header(ws2, len(DT[0]))
for row in ws2.iter_rows(min_row=2):
    for cell in row: cell.alignment=wrap; cell.border=border
for i,w in enumerate([8,16,16,16,12,44],1): ws2.column_dimensions[chr(64+i)].width=w
ws3 = wb.create_sheet("说明")
for r in [["项目","Halo 博客功能测试（开源项目功能测试，基础测试主项目）"],["版本","Halo 2.20.18 LTS"],
 ["用例总数","42（TC01–TC42）"],["执行方式","自动化执行：浏览器自动化(Playwright)+接口(requests)+H2 SQL"],
 ["实际结果","自动化执行观察；复核见复跑验证表；用例设计：等价类/边界值/场景法/判定表"],
 ["缺陷","2 严重（BUG-H01 slug唯一性·UI可复现、BUG-H02 评论version校验）+ 1 一般（BUG-H03 摘要生成NPE·TC42）= 3 个，均绑定用例"],
 ["统计","42 条：通过 34 / 观察项 3（TC22/23/24 待产品确认）/ 失败 5 / 阻塞 0"],
 ["判定表","评论前台展示规则 approved×hidden（R1–R4 均已执行），见判定表子表"]]:
    ws3.append(r)
ws3.column_dimensions["A"].width=16; ws3.column_dimensions["B"].width=84
for row in ws3.iter_rows():
    for cell in row: cell.alignment=wrap
wb.save(os.path.join(ROOT,"01-测试用例表.xlsx"))

# ---------- 缺陷表 xlsx ----------
wb2 = Workbook(); wsb = wb2.active; wsb.title="缺陷记录"
wsb.append(BHEAD)
for r in BUGS: wsb.append(r)
style_header(wsb, len(BHEAD))
for row in wsb.iter_rows(min_row=2):
    for cell in row: cell.alignment=wrap; cell.border=border
for i,w in enumerate([18,34,10,8,46,34,46,26,30,30,34,34,30],1):
    wsb.column_dimensions[chr(64+i)].width=w
wsb.freeze_panes="A2"
wb2.save(os.path.join(ROOT,"02-缺陷记录.xlsx"))
print("OK cases=", len(C), "bugs=", len(BUGS))