# -*- coding: utf-8 -*-
"""生成 Halo 功能测试用例表（md+xlsx，40条12字段+判定表）与缺陷记录 xlsx（禅道格式）。
实际结果为自动化执行观察；复核见复跑验证表。"""
import os, json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, "evidence")
res = {r["tc"]: r for r in json.load(open(os.path.join(EV,"results-TC16-40.json"), encoding="utf-8"))}
ui = {r["tc"]: r for r in json.load(open(os.path.join(EV,"results-ui.json"), encoding="utf-8"))}
tc41 = json.load(open(os.path.join(EV,"results-tc41.json"), encoding="utf-8"))
tc42 = json.load(open(os.path.join(EV,"results-tc42.json"), encoding="utf-8"))

# 12字段: 编号 模块 标题 前置条件 操作步骤 测试数据 预期结果 优先级 用例类型 实际结果 缺陷编号 备注
C = []
def add(tc, mod, title, pre, steps, data, expect, pri, typ, actual, bug="", note=""):
    C.append([tc, mod, title, pre, steps, data, expect, pri, typ, actual, bug, note])

# TC01-04 系统初始化（浏览器自动化执行）
add("TC01","系统初始化","初始化页空表单提交","全新部署，未初始化","打开 /console 初始化页；不填任何字段点初始化","空表单","拦截提交，必填项原生提示，焦点落到首个必填项","P1","异常","提交被拦截，原生必填提示“请填写此字段。”，焦点落到第一个必填项","","浏览器自动化执行")
add("TC02","系统初始化","两次密码不一致","初始化页","填写用户名/邮箱，密码与确认密码不同，提交","password=Aa@123456, confirm=Aa@654321","拦截，确认密码框提示不匹配，未创建系统","P1","异常","拦截，确认密码框提示“确认密码不匹配”，未创建系统","","")
add("TC03","系统初始化","邮箱格式非法","初始化页","邮箱填 not-an-email，其余合法，提交","email=not-an-email","拦截，提示邮箱需含@","P2","格式","拦截，提示“请在电子邮件地址中包括”@“。”","","")
add("TC04","系统初始化","合法信息初始化成功","初始化页","填写合法站点名/用户名/密码/邮箱，提交","站点名=测试博客, admin/Admin@12345","初始化成功，跳转登录页","P0","正常","初始化成功，跳转 /login?authentication_required，站点名“测试博客”","","冒烟核心流程")
# TC05-07 登录认证
add("TC05","登录认证","登录页空提交","已初始化","打开 /login，不填用户名密码点登录","空","拦截，用户名/密码必填提示","P1","异常","拦截，用户名/密码原生必填提示","","")
add("TC06","登录认证","错误密码登录","已初始化","用户名 admin，错误密码，登录","admin/wrongpass","登录失败，提示无效凭证，停留在登录页","P1","异常","跳转 /login?error=invalid-credential&method=local，红框“无效的凭证。”，用户名框被清空","","")
add("TC07","登录认证","正确密码登录","已初始化","admin + 正确密码登录","admin/Admin@12345","进入控制台仪表板，生成登录提醒","P0","正常","进入控制台仪表板；通知中心生成登录提醒（含时间/IP/浏览器）","","冒烟核心流程")
# TC08-10 用户管理
add("TC08","用户管理","新建用户空提交","管理员登录","用户管理点新建，不填字段直接保存","空","拦截，提示字段未正确填写","P1","异常","拦截，toast“抱歉，部分字段未被正确填写。”；仅角色项有inline错误“角色不得留空。”，其余必填项无单独inline提示","","附观察OBS-01：必填inline提示不一致")
add("TC09","用户管理","用户名重复","管理员登录","新建用户用户名填已存在的 admin","username=admin","拦截，提示用户名已存在","P1","重复","拦截，toast“用户名 admin 已存在，请更换用户名后重试。”","","")
add("TC10","用户管理","新建投稿者用户","管理员登录","新建用户 contrib01，角色投稿者，保存","contrib01/Contrib@12345, 角色=post-contributor","保存成功，列表出现 contrib01（投稿者）","P0","正常","toast“保存成功”，用户列表出现 contrib01（投稿者）","","为权限矩阵准备账号")
# TC11-15 文章基础与别名
add("TC11","文章管理","新建文章不填标题保存","管理员登录","新建文章，不填标题直接保存","标题空","保存成功，落库默认标题“未命名文章”","P2","空值","“保存成功”，落库标题为默认“未命名文章”，别名 wei-ming-ming-wen-zhang（默认标题拼音）","","默认设计")
add("TC12","文章管理","文章填标题保存并写入正文","管理员登录","新建文章A填标题保存；正文经接口写入并回读","标题=测试文章A：发布流程验证, 正文HTML","标题落库正确，正文回读一致","P0","正常","标题落库正确；富文本编辑器不接受自动化键入，正文改用 PUT /posts/{name}/content 写入（rawType=HTML）回读一致","","正文写入接口需含 content 字段")
add("TC13","文章管理","文章别名改为已存在值","管理员登录，存在 hello-halo","文章A别名改为已存在的 hello-halo，保存","slug=hello-halo（已被占用）","应做唯一性校验并拦截","P1","重复","“保存成功”，未做唯一性校验；落库两篇文章 slug 均为 hello-halo","BUG-H01","失败→缺陷")
add("TC14","文章管理","别名冲突后前台固定链接占用","TC13后发布文章A","发布文章A，访问 /archives/hello-halo 与公开列表","slug=hello-halo","冲突slug不应导致固定链接被占用","P1","场景","前台与公开接口均返回文章A，原 Hello Halo 固定链接被占用；公开列表两条 permalink 相同","BUG-H01","BUG-H01影响证据")
add("TC15","文章管理","文章别名改回合法值","TC13后","文章A别名改回 test-post-a，保存","slug=test-post-a","保存成功，slug恢复唯一","P2","正常","“保存成功”","","修复BUG-H01现场后核对SQL03=1")
# TC16-21 文章状态流转（接口执行）
def A(tc): return res[tc]["obs"]
add("TC16","文章状态流转","新建文章保存为草稿","管理员登录","POST /posts，publish=false","title=测试文章B, slug=test-post-b, publish=false","创建成功，草稿不出现在前台公开列表","P0","正常",A("TC16"),"","接口执行")
add("TC17","文章状态流转","发布文章前台可见","TC16草稿存在","PUT /posts/{name}/publish；查公开列表与前台文章页","name=postB","发布成功，公开列表含B，前台文章页200且正文可见","P0","状态流转",A("TC17"),"","接口+前台渲染取证")
add("TC18","文章状态流转","取消发布前台不可见","TC17已发布","PUT /posts/{name}/unpublish；查公开列表","name=postB","撤回成功，公开列表不再含B","P1","状态流转",A("TC18"),"","")
add("TC19","文章状态流转","删除文章进回收站","文章B存在","PUT /posts/{name}/recycle；查 spec.deleted","name=postB","软删成功，deleted=true，前台不可见","P1","状态流转",A("TC19"),"","")
add("TC20","文章状态流转","回收站恢复文章","TC19已进回收站","PATCH /spec/deleted=false；单读","name=postB","恢复成功，deleted=false，可单读","P1","状态流转",A("TC20"),"","json-patch+json")
add("TC21","文章状态流转","彻底删除文章不可恢复","文章B存在","DELETE ext /posts/{name}；再单读","name=postB","硬删成功，再查404","P1","状态流转",A("TC21"),"","")
# TC22-24 边界
add("TC22","文章边界校验","文章标题300字符","管理员登录","POST /posts，标题300字","title=长×300","按产品规范处理（限长或接受）","P2","边界",A("TC22"),"","观察项，待产品确认（官方文档未明确标题限长，API接受300字）")
add("TC23","文章边界校验","别名含空格/中文/特殊符","管理员登录","POST /posts，slug含空格中文特殊符","slug=测试 别名!@#","按别名规范处理（拒绝或规范化）","P2","格式",A("TC23"),"","观察项，待产品确认（官方文档未明确别名格式规范，API原样接受）")
add("TC24","文章边界校验","空正文文章发布","管理员登录","POST /posts，content=''，publish=true；查前台","content=空","按产品规范处理（拦截或允许）","P2","空值",A("TC24"),"","观察项，待产品确认（官方文档未明确空正文限制，API允许发布）")
# TC25-27 分类标签
add("TC25","分类与标签","新建分类落库","管理员登录","POST ext /categories","displayName=功能测试分类, slug=qa-cat","创建成功，落库slug=qa-cat","P1","正常",A("TC25"),"","")
add("TC26","分类与标签","文章关联分类","TC25分类存在，文章A存在","PATCH postA /spec/categories=[cat]；查前台分类页","postA, category=qa-cat","关联成功，前台分类页展示文章A","P1","正常",A("TC26")+"；"+ui["TC26-ui"]["obs"],"","接口+前台分类页取证")
add("TC27","分类与标签","新建标签并关联文章","管理员登录，文章A存在","POST ext /tags；PATCH postA /spec/tags；查前台标签页","displayName=功能测试标签, slug=qa-tag","创建并关联成功，前台标签页展示文章A","P1","正常",A("TC27")+"；"+ui["TC27-ui"]["obs"],"","接口+前台标签页取证")
# TC28-31 评论
add("TC28","评论管理","游客评论创建待审核","文章A允许评论","POST ext /comments，游客owner，approved默认","raw=游客评论TC28, owner.kind=Email","创建成功，approved=false（待审核）","P0","正常",A("TC28"),"","报文需含creationTimestamp")
add("TC29","评论管理","管理员审核通过评论","TC28评论待审核","PATCH /spec/approved=true；查公开评论接口与前台组件","comment=c28","审核成功，前台展示该评论","P0","状态流转",A("TC29")+"；"+ui["TC29-ui"]["obs"],"","公开评论接口total=3，组件“3 条评论”")
add("TC30","评论管理","评论空内容提交","文章A允许评论","POST ext /comments，raw=''","raw=空","拒绝，必填校验","P1","空值",A("TC30"),"","HTTP 400 Schema Violation")
add("TC31","评论管理","注册用户评论待审核","contrib01存在","POST /comments，owner=User/contrib01","owner.kind=User, name=contrib01","创建成功，approved=false","P1","正常",A("TC31"),"","管理端构造注册用户owner")
# TC32-33 缺陷
add("TC32","评论引用校验","评论subjectRef缺version仍被接受","文章A存在","POST ext /comments，subjectRef去掉version","subjectRef无version","应拒绝非法引用","P1","异常",A("TC32"),"BUG-H02","失败→缺陷")
add("TC33","评论引用校验","后台评论列表受脏数据影响","TC32脏评论落库","GET console /comments","page=1,size=20","列表应正常返回","P1","场景",A("TC33"),"BUG-H02","失败→缺陷，500 Version must not be blank")
add("TC34","权限矩阵","投稿者登录进入控制台","contrib01存在","login contrib01/Contrib@12345","contrib01/Contrib@12345","登录成功","P1","正常",A("TC34"),"","")
add("TC35","权限矩阵","投稿者访问用户管理被拒","contrib01登录","contrib01 GET /users","page=1,size=20","拒绝（401/403）","P0","权限",A("TC35"),"","")
add("TC36","权限矩阵","投稿者修改他人文章被拒","contrib01登录，文章A属admin","contrib01 PUT postA/content","raw=投稿者篡改","拒绝（401/403）","P0","权限",A("TC36"),"","")
add("TC37","权限矩阵","游客访问控制台接口被拒","无会话","无会话 GET console /posts","无SESSION","拒绝或重定向登录（401/403/302）","P0","权限",A("TC37"),"","")
add("TC38","权限矩阵","游客访问后台页面重定向登录","无会话","无会话 GET /console","无SESSION","302重定向到/login","P1","权限",A("TC38"),"","")
add("TC39","评论展示判定表","判定表-未审核不展示","文章A允许评论","创建approved=false,hidden=false评论；查公开评论接口","approved=false, hidden=false","前台不展示","P1","判定表",A("TC39")+"；"+ui["TC39-ui"]["obs"],"","判定表R2")
add("TC40","评论展示判定表","判定表-已审核但隐藏不展示","文章A允许评论","创建approved=true,hidden=true评论；查公开评论接口","approved=true, hidden=true","前台不展示","P1","判定表",A("TC40")+"；"+ui["TC40-ui"]["obs"],"","判定表R3")
add("TC41","评论展示判定表","判定表R4-未审核且隐藏不展示","文章A允许评论","创建approved=false,hidden=true评论；查公开评论接口","approved=false, hidden=true","前台不展示","P1","判定表",tc41["obs"],"","判定表R4，已执行")
add("TC42","文章摘要生成","接口建文章autoGenerate=true且content缺失","管理员登录","POST console/posts，excerpt.autoGenerate=true，content仅给raw缺content字段；观察服务端日志与前台","autoGenerate=true, content缺content字段","摘要生成应拒绝或容错，不应NPE阻塞发布","P2","异常",tc42["obs"],"BUG-H03","失败→缺陷，绑定BUG-H03；接口异常输入触发，普通UI不触发")

assert len(C)==42, len(C)
HEAD = ["用例编号","模块","用例标题","前置条件","操作步骤","测试数据","预期结果","优先级","用例类型","实际结果","缺陷编号","备注"]
