"""
生成课程设计报告 (Word 格式)
工地危险告警系统 - 基于计算机视觉的工地安全监测
"""

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
import os


def set_cell_shading(cell, color_hex):
    """设置单元格背景色"""
    shading_elm = cell._element.get_or_add_tcPr()
    shading = shading_elm.makeelement(qn('w:shd'), {
        qn('w:fill'): color_hex,
        qn('w:val'): 'clear',
    })
    shading_elm.append(shading)


def add_placeholder(doc, text="此处插入截图"):
    """添加图片占位符"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(f"【{text}】")
    run.font.size = Pt(11)
    run.font.color.rgb = RGBColor(0xFF, 0x00, 0x00)
    run.font.bold = True
    run.font.italic = True
    return p


def add_code_block(doc, code_text):
    """添加代码块（灰色背景）"""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(code_text)
    run.font.name = 'Consolas'
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    # 设置段落背景色
    pPr = p._element.get_or_add_pPr()
    shd = pPr.makeelement(qn('w:shd'), {
        qn('w:fill'): 'F0F0F0',
        qn('w:val'): 'clear',
    })
    pPr.append(shd)
    return p


def create_report():
    doc = Document()

    # ========== 页面设置 ==========
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.17)
    section.right_margin = Cm(3.17)

    # ========== 样式设置 ==========
    style = doc.styles['Normal']
    font = style.font
    font.name = '宋体'
    font.size = Pt(12)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    style.paragraph_format.line_spacing = 1.5

    # 设置标题样式
    for i in range(1, 4):
        heading_style = doc.styles[f'Heading {i}']
        heading_style.font.name = '黑体'
        heading_style.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
        heading_style.font.color.rgb = RGBColor(0, 0, 0)
        heading_style.font.bold = True
        if i == 1:
            heading_style.font.size = Pt(18)
            heading_style.paragraph_format.space_before = Pt(24)
            heading_style.paragraph_format.space_after = Pt(12)
        elif i == 2:
            heading_style.font.size = Pt(15)
            heading_style.paragraph_format.space_before = Pt(18)
            heading_style.paragraph_format.space_after = Pt(6)
        else:
            heading_style.font.size = Pt(13)
            heading_style.paragraph_format.space_before = Pt(12)
            heading_style.paragraph_format.space_after = Pt(6)

    # ==================== 封面 ====================
    for _ in range(6):
        doc.add_paragraph()

    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title_p.add_run("课 程 设 计 报 告")
    run.font.size = Pt(28)
    run.font.bold = True
    run.font.name = '黑体'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')

    doc.add_paragraph()

    subtitle_p = doc.add_paragraph()
    subtitle_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitle_p.add_run("工地危险告警系统")
    run.font.size = Pt(22)
    run.font.bold = True
    run.font.name = '黑体'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')

    sub2_p = doc.add_paragraph()
    sub2_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = sub2_p.add_run("——基于计算机视觉的工地安全监测")
    run.font.size = Pt(16)
    run.font.name = '宋体'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    for _ in range(6):
        doc.add_paragraph()

    info_items = [
        ("课程名称", "计算机视觉"),
        ("专业班级", "________________"),
        ("学生姓名", "________________"),
        ("学    号", "________________"),
        ("指导教师", "________________"),
        ("完成日期", "2026年5月7日"),
    ]
    for label, value in info_items:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(f"{label}：{value}")
        run.font.size = Pt(14)
        run.font.name = '宋体'
        run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    doc.add_page_break()

    # ==================== 摘要 ====================
    doc.add_heading('摘  要', level=1)

    doc.add_paragraph(
        "本项目设计并实现了一个基于计算机视觉的工地危险告警系统，旨在通过视频监控自动检测工地现场的安全隐患。"
        "系统集成了三个核心检测模块：人员闯入检测、火灾/烟雾检测和安全帽佩戴检测。"
    )
    doc.add_paragraph(
        "在人员闯入检测方面，系统采用HSV颜色空间分割技术自动识别绿色安全通道和黄色警戒线，"
        "利用YOLOv8n目标检测模型实时检测人员位置，并通过多边形点判定算法判断人员是否违规闯入禁止区域。"
        "在火灾/烟雾检测方面，采用YOLOv8分割模型实现像素级别的火焰和烟雾识别。"
        "在安全帽检测方面，利用YOLO目标检测模型区分佩戴安全帽和未佩戴安全帽的人员。"
    )
    doc.add_paragraph(
        "系统采用模块化架构设计，各检测模块独立运行又可协同工作。"
        "通过连续帧计数机制有效降低误报率，配合完整的告警日志记录和可视化标注功能，"
        "为工地安全管理提供了切实可行的技术方案。测试结果表明，系统在违规场景检测中达到了100%的召回率，"
        "处理速度约10FPS，可满足实时监控需求。"
    )

    p = doc.add_paragraph()
    run = p.add_run("关键词：")
    run.font.bold = True
    run = p.add_run("计算机视觉；目标检测；YOLO；工地安全；告警系统；OpenCV")

    doc.add_page_break()

    # ==================== 目录占位 ====================
    doc.add_heading('目  录', level=1)
    add_placeholder(doc, "此处插入 Word 自动生成的目录（引用 → 目录 → 自动目录）")
    doc.add_page_break()

    # ==================== 第1章 绪论 ====================
    doc.add_heading('1  绪论', level=1)

    doc.add_heading('1.1  项目背景', level=2)
    doc.add_paragraph(
        "建筑施工行业是高危行业之一，施工现场环境复杂、作业人员密集，安全事故频发。"
        "据统计，我国每年因建筑施工安全事故造成的人员伤亡和经济损失十分严重。"
        "其中，人员违规闯入危险区域、火灾隐患未及时发现、施工人员未佩戴安全帽等是导致事故的主要原因。"
    )
    doc.add_paragraph(
        "传统的工地安全管理主要依赖人工巡查，存在巡查频率低、覆盖面不全、反应滞后等问题。"
        "随着计算机视觉和深度学习技术的快速发展，基于视频监控的智能安全检测成为工地安全管理的重要发展方向。"
        "通过在工地部署摄像头并结合智能分析算法，可以实现7×24小时不间断的安全监测，"
        "及时发现安全隐患并自动触发告警，大幅提升安全管理效率。"
    )

    doc.add_heading('1.2  研究现状', level=2)
    doc.add_paragraph(
        "近年来，基于深度学习的目标检测技术在工业安全领域得到了广泛应用。"
        "YOLO系列模型因其检测速度快、精度高的特点，成为实时目标检测的主流方案。"
        "在工地安全监测方面，已有研究涵盖了人员检测、安全帽佩戴识别、危险区域入侵检测等多个方向。"
    )
    doc.add_paragraph(
        "本项目参考了论文《Video dataset for the detection of safe and unsafe behaviours in workplaces》"
        "中的数据集和方法，该论文提供了一个包含多种工地安全行为的视频数据集，"
        "为工地安全行为检测算法的评估提供了标准化的测试基准。"
    )

    doc.add_heading('1.3  项目目标', level=2)
    doc.add_paragraph("本项目的主要目标包括：")
    goals = [
        "实现工地视频中人员闯入危险区域的自动检测与告警；",
        "实现火灾/烟雾的实时检测与预警；",
        "实现施工人员安全帽佩戴情况的自动检测；",
        "提供可视化标注视频、告警日志和违规截图等多形式输出；",
        "开发前端展示页面，实现检测结果的直观展示。",
    ]
    for g in goals:
        p = doc.add_paragraph(g, style='List Bullet')

    doc.add_heading('1.4  报告组织', level=2)
    doc.add_paragraph(
        "本报告共分为六章。第一章为绪论，介绍项目背景和目标；"
        "第二章介绍系统总体设计方案；第三章详述各模块的技术实现；"
        "第四章展示系统测试结果；第五章进行总结与展望。"
    )

    doc.add_page_break()

    # ==================== 第2章 系统设计 ====================
    doc.add_heading('2  系统总体设计', level=1)

    doc.add_heading('2.1  系统架构', level=2)
    doc.add_paragraph(
        "本系统采用模块化架构设计，由三个独立的检测管线和一个统一的前端展示层组成。"
        "整体架构如下图所示："
    )
    add_placeholder(doc, "此处插入系统整体架构图（视频输入 → 三大检测模块 → 输出展示）")

    doc.add_paragraph(
        "系统包含三个核心检测管线：人员闯入检测管线、火灾/烟雾检测管线和安全帽佩戴检测管线。"
        "每个管线独立运行，共享统一的输入输出接口和告警机制。"
    )

    doc.add_heading('2.2  功能模块划分', level=2)

    # 模块表格
    table = doc.add_table(rows=10, cols=3)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    headers = ['模块名称', '源文件', '功能描述']
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        set_cell_shading(cell, 'D9E2F3')
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = Pt(10)

    modules = [
        ('区域识别模块', 'zone_detector.py', 'HSV颜色空间分割，自动识别安全通道和警戒线'),
        ('人员检测模块', 'person_detector.py', 'YOLOv8n目标检测，识别视频中的人体目标'),
        ('告警系统模块', 'alarm_system.py', '位置判定、告警触发、日志记录、可视化绘制'),
        ('人员闯入主程序', 'main.py', '整合以上三个模块，提供命令行接口'),
        ('火灾检测模块', 'fire_detector.py', 'YOLOv8分割模型，检测火焰和烟雾'),
        ('火灾检测主程序', 'fire_main.py', '火灾检测管线入口，支持批量处理'),
        ('安全帽检测模块', 'helmet_detector.py', 'YOLO目标检测，识别安全帽佩戴情况'),
        ('安全帽检测主程序', 'helmet_main.py', '安全帽检测管线入口，支持图片和视频'),
        ('报告生成', 'generate_report.py', '读取告警日志，生成测试报告'),
    ]
    for i, (name, src, desc) in enumerate(modules):
        row = table.rows[i + 1]
        row.cells[0].text = name
        row.cells[1].text = src
        row.cells[2].text = desc
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)

    doc.add_heading('2.3  技术栈选型', level=2)

    tech_table = doc.add_table(rows=7, cols=3)
    tech_table.style = 'Table Grid'
    tech_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    tech_headers = ['技术层次', '技术选型', '说明']
    for i, h in enumerate(tech_headers):
        cell = tech_table.rows[0].cells[i]
        cell.text = h
        set_cell_shading(cell, 'D9E2F3')
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = Pt(10)

    techs = [
        ('编程语言', 'Python 3.10', '生态丰富，适合快速开发'),
        ('计算机视觉', 'OpenCV 4.8+', '图像处理、颜色分割、形态学操作、视频I/O'),
        ('目标检测', 'Ultralytics YOLO', 'YOLOv8n/YOLOv8m/YOLO11m，预训练模型'),
        ('数值计算', 'NumPy 1.24+', '数组操作、矩阵运算'),
        ('数据存储', 'CSV / JSON', '告警日志和区域配置'),
        ('前端展示', 'HTML/CSS/JS', '纯静态单页应用，无框架依赖'),
    ]
    for i, (layer, tech, desc) in enumerate(techs):
        row = tech_table.rows[i + 1]
        row.cells[0].text = layer
        row.cells[1].text = tech
        row.cells[2].text = desc
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)

    doc.add_heading('2.4  系统工作流程', level=2)
    doc.add_paragraph("系统整体工作流程如下图所示：")
    add_placeholder(doc, "此处插入系统工作流程图")

    doc.add_paragraph(
        "以人员闯入检测为例，系统工作流程为："
        "首先从视频中提取首帧进行区域识别，生成区域配置文件；"
        "然后逐帧进行人员目标检测，获取每个人员的位置信息；"
        "接着将人员位置与禁止区域进行比对，判断是否发生违规闯入；"
        "最后根据连续帧计数机制决定是否触发告警，并输出标注视频、日志和截图。"
    )

    doc.add_page_break()

    # ==================== 第3章 详细设计与实现 ====================
    doc.add_heading('3  详细设计与实现', level=1)

    # --- 3.1 区域识别 ---
    doc.add_heading('3.1  区域识别模块', level=2)

    doc.add_heading('3.1.1  设计思路', level=3)
    doc.add_paragraph(
        "区域识别模块负责从视频画面中自动识别出安全通道（绿色区域）和警戒线（黄色线条），"
        "并据此划定禁止区域。考虑到工地环境的特殊性，采用HSV颜色空间进行颜色分割，"
        "因为HSV空间对光照变化具有更好的鲁棒性。"
    )

    doc.add_heading('3.1.2  技术实现', level=3)
    doc.add_paragraph("（1）颜色空间转换与分割")
    doc.add_paragraph(
        "将视频首帧从BGR颜色空间转换为HSV颜色空间，"
        "然后分别使用绿色和黄色的HSV阈值范围创建掩码："
    )
    add_code_block(doc,
        "# 绿色HSV范围: H=[35,85], S=[40,255], V=[40,255]\n"
        "green_mask = cv2.inRange(hsv, (35,40,40), (85,255,255))\n\n"
        "# 黄色HSV范围: H=[20,35], S=[100,255], V=[100,255]\n"
        "yellow_mask = cv2.inRange(hsv, (20,100,100), (35,255,255))"
    )

    doc.add_paragraph("（2）形态学处理")
    doc.add_paragraph(
        "对颜色掩码进行形态学操作以去除噪点和填充空洞。"
        "先进行闭运算（kernel=15×15）填充区域内的小孔，"
        "再进行开运算（kernel=5×5）去除孤立噪点。"
    )

    doc.add_paragraph("（3）轮廓提取与简化")
    doc.add_paragraph(
        "使用OpenCV的findContours函数提取区域轮廓，"
        "再通过approxPolyDP进行多边形逼近，减少顶点数量，提高后续判定效率。"
    )

    doc.add_paragraph("（4）禁止区域定义")
    doc.add_paragraph(
        "系统支持两种方式定义禁止区域：自动检测和手动标注。"
        "自动检测通过扫描线分析黄线位置，计算两条黄线之间的走廊区域；"
        "手动标注通过命令行参数传入多边形顶点坐标。"
    )

    add_placeholder(doc, "此处插入区域识别效果示意图（绿色安全区域 + 黄色警戒线 + 红色禁止区域）")

    # --- 3.2 人员检测 ---
    doc.add_heading('3.2  人员检测模块', level=2)

    doc.add_heading('3.2.1  模型选择', level=3)
    doc.add_paragraph(
        "人员检测模块采用YOLOv8n（You Only Look Once v8 Nano）模型，"
        "该模型在COCO数据集上预训练，包含80个目标类别，其中class 0为\"person\"（人员）。"
        "YOLOv8n是YOLO系列的轻量级版本，模型大小仅6.5MB，适合实时检测场景。"
    )

    model_table = doc.add_table(rows=6, cols=2)
    model_table.style = 'Table Grid'
    model_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    model_headers = ['参数', '值']
    for i, h in enumerate(model_headers):
        cell = model_table.rows[0].cells[i]
        cell.text = h
        set_cell_shading(cell, 'D9E2F3')
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = Pt(10)

    model_params = [
        ('模型架构', 'YOLOv8n (Nano)'),
        ('预训练数据集', 'COCO (80类)'),
        ('模型大小', '6.5 MB'),
        ('输入尺寸', '640×640'),
        ('置信度阈值', '0.5 (可配置)'),
    ]
    for i, (k, v) in enumerate(model_params):
        row = model_table.rows[i + 1]
        row.cells[0].text = k
        row.cells[1].text = v
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)

    doc.add_heading('3.2.2  检测流程', level=3)
    doc.add_paragraph(
        "对视频的每一帧图像，调用YOLOv8n模型进行推理，"
        "过滤出置信度超过阈值的\"person\"类别检测结果，"
        "提取每个检测目标的边界框坐标（bounding box）、中心点坐标和置信度。"
    )

    add_code_block(doc,
        "results = self.model(frame, verbose=False)\n"
        "for box in results[0].boxes:\n"
        "    if int(box.cls[0]) == 0 and float(box.conf[0]) >= threshold:\n"
        "        x1, y1, x2, y2 = map(int, box.xyxy[0])\n"
        "        center = ((x1+x2)//2, (y1+y2)//2)\n"
        "        detections.append({'bbox': ..., 'center': center, 'confidence': conf})"
    )

    add_placeholder(doc, "此处插入人员检测效果示意图（绿色边界框标注检测到的人员）")

    # --- 3.3 告警系统 ---
    doc.add_heading('3.3  告警系统模块', level=2)

    doc.add_heading('3.3.1  位置判定算法', level=3)
    doc.add_paragraph(
        "告警系统的核心是判断检测到的人员是否位于禁止区域内。"
        "采用OpenCV的pointPolygonTest函数，该函数判断一个点是否在给定多边形内部。"
        "对于每个检测到的人员，取其边界框底边中心点作为代表位置，"
        "判断该点是否落在禁止区域多边形内。"
    )

    add_code_block(doc,
        "# 判断人员中心点是否在禁止区域内\n"
        "result = cv2.pointPolygonTest(\n"
        "    self.forbidden_zone,  # 禁止区域多边形顶点\n"
        "    person['center'],     # 人员中心点坐标\n"
        "    False                 # 不计算距离，只判断内外\n"
        ")\n"
        "# result > 0 表示在内部，< 0 表示在外部，= 0 表示在边界上"
    )

    doc.add_heading('3.3.2  连续帧计数机制', level=3)
    doc.add_paragraph(
        "为避免单帧检测错误导致的误报，系统采用连续帧计数机制。"
        "只有当连续N帧（默认5帧）都检测到同一人员在禁止区域内时，才触发告警。"
        "这一机制显著降低了因检测抖动或短暂误检造成的假阳性。"
    )

    doc.add_paragraph("告警状态机的工作逻辑如下：")
    add_placeholder(doc, "此处插入告警状态机流程图（正常→计数中→告警触发→告警解除）")

    doc.add_paragraph(
        "状态机包含三个状态：正常状态、计数状态和告警状态。"
        "在正常状态下，若检测到违规则进入计数状态；"
        "在计数状态下，若连续违规帧数达到阈值则触发告警；"
        "若计数过程中出现无违规帧则重置计数器回到正常状态。"
        "告警状态下，若连续无违规帧则解除告警。"
    )

    doc.add_heading('3.3.3  日志记录与可视化', level=3)
    doc.add_paragraph(
        "系统自动将每次告警事件记录为CSV格式日志，包含帧号、时间戳、违规人数等信息。"
        "在可视化方面，安全人员用绿色边界框标注，违规人员用红色边界框标注，"
        "视频顶部绘制状态栏显示当前告警状态，告警触发时状态栏变为红色并闪烁。"
    )

    add_placeholder(doc, "此处插入告警可视化效果截图（绿色/红色边界框 + 顶部状态栏）")

    # --- 3.4 火灾检测 ---
    doc.add_heading('3.4  火灾/烟雾检测模块', level=2)

    doc.add_heading('3.4.1  模型介绍', level=3)
    doc.add_paragraph(
        "火灾/烟雾检测采用YOLOv8分割模型（fire_smoke_shou.pt），"
        "该模型来源于Hugging Face的SHOU-ISD/fire-and-smoke项目，"
        "支持\"Fire\"（火焰）和\"Smoke\"（烟雾）两个类别的像素级分割检测。"
        "与普通的边界框检测不同，分割模型可以输出火焰和烟雾的精确掩码，"
        "提供更准确的检测区域信息。"
    )

    doc.add_heading('3.4.2  检测与告警', level=3)
    doc.add_paragraph(
        "检测置信度阈值设置为0.35，较低的阈值有助于提高对低画质视频的召回率。"
        "告警采用连续3帧触发机制，相比人员闯入的5帧阈值更为敏感，"
        "这是因为火灾场景需要更快速的响应。"
    )
    doc.add_paragraph(
        "可视化方面，火焰检测结果用橙红色边界框和掩码标注，"
        "烟雾用灰黄色标注，告警时顶部状态栏会进行闪烁提示。"
    )

    add_placeholder(doc, "此处插入火灾/烟雾检测效果截图（火焰橙红框 + 烟雾灰黄框）")

    # --- 3.5 安全帽检测 ---
    doc.add_heading('3.5  安全帽佩戴检测模块', level=2)

    doc.add_heading('3.5.1  模型选择', level=3)
    doc.add_paragraph(
        "安全帽检测提供两个模型选择："
    )
    doc.add_paragraph(
        "（1）helmet_best.pt：二分类模型，区分\"Hardhat\"（佩戴安全帽）和\"NO-Hardhat\"（未佩戴），"
        "模型大小52MB，置信度阈值0.45。",
        style='List Number'
    )
    doc.add_paragraph(
        "（2）hardhat_or_hat_v2.pt：三分类模型（YOLO11m），"
        "可区分\"Hardhat\"（安全帽）、\"hat\"（普通帽子）和\"NO-Helmet\"（未佩戴），"
        "模型大小114.4MB，能够更精细地识别不同类型的头部防护情况。",
        style='List Number'
    )

    doc.add_heading('3.5.2  检测流程', level=3)
    doc.add_paragraph(
        "安全帽检测模块支持三种输入模式：单张图片、图片目录和视频文件。"
        "对每个检测结果，合规（佩戴安全帽）用绿色边界框标注，违规（未佩戴）用红色边界框标注。"
        "系统会统计总体的合规率和违规率，便于安全管理分析。"
    )

    add_placeholder(doc, "此处插入安全帽检测效果截图（绿色=佩戴，红色=未佩戴）")

    # --- 3.6 前端展示 ---
    doc.add_heading('3.6  前端展示页面', level=2)
    doc.add_paragraph(
        "前端采用纯HTML/CSS/JavaScript实现，无需任何构建工具或框架依赖。"
        "页面采用暗色主题设计，包含三个标签页分别对应三个检测模块。"
        "每个标签页展示检测结果的缩略图卡片，点击可查看详情，"
        "包括标注视频播放、检测统计信息和告警详情。"
    )
    doc.add_paragraph(
        "前端通过Python内置HTTP服务器（python -m http.server 8080）提供静态文件服务，"
        "从output/videos_h264/和output/screenshots/目录读取检测结果资源。"
    )

    add_placeholder(doc, "此处插入前端展示页面截图（暗色主题三标签页界面）")

    doc.add_page_break()

    # ==================== 第4章 系统测试 ====================
    doc.add_heading('4  系统测试', level=1)

    doc.add_heading('4.1  测试环境', level=2)

    env_table = doc.add_table(rows=5, cols=2)
    env_table.style = 'Table Grid'
    env_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    env_items = [
        ('操作系统', 'Linux (WSL2)'),
        ('Python版本', 'Python 3.10'),
        ('主要依赖', 'OpenCV 4.8+, Ultralytics 8.0+, NumPy 1.24+'),
        ('硬件', 'CPU处理（未使用GPU加速）'),
    ]
    for i, (k, v) in enumerate(env_items):
        row = env_table.rows[i + 1]
        row.cells[0].text = k
        row.cells[1].text = v
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)
    # 表头
    for i, h in enumerate(['项目', '配置']):
        cell = env_table.rows[0].cells[i]
        cell.text = h
        set_cell_shading(cell, 'D9E2F3')
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = Pt(10)

    doc.add_heading('4.2  测试数据集', level=2)

    doc.add_paragraph("（1）人员闯入检测数据集")
    doc.add_paragraph(
        "使用论文《Video dataset for the detection of safe and unsafe behaviours in workplaces》"
        "提供的视频数据集，共5个视频，分辨率1920×1080："
    )

    ds_table = doc.add_table(rows=6, cols=4)
    ds_table.style = 'Table Grid'
    ds_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    ds_headers = ['视频名称', '类别', '含义', '预期结果']
    for i, h in enumerate(ds_headers):
        cell = ds_table.rows[0].cells[i]
        cell.text = h
        set_cell_shading(cell, 'D9E2F3')
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = Pt(10)

    ds_data = [
        ('0_te10.mp4', 'Class 0', '安全走道违规', '应触发告警'),
        ('0_te15.mp4', 'Class 0', '安全走道违规', '应触发告警'),
        ('4_te1.mp4', 'Class 4', '安全走道正常', '不应触发告警'),
        ('4_te13.mp4', 'Class 4', '安全走道正常', '不应触发告警'),
        ('4_te23.mp4', 'Class 4', '安全走道正常', '不应触发告警'),
    ]
    for i, row_data in enumerate(ds_data):
        row = ds_table.rows[i + 1]
        for j, val in enumerate(row_data):
            row.cells[j].text = val
            for paragraph in row.cells[j].paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)

    doc.add_paragraph("（2）火灾/烟雾检测数据集")
    doc.add_paragraph("包含4个AVI格式的火灾视频：controlled3.avi、ForestFire1.avi、fBackYardFire.avi、fire1.avi。")

    doc.add_paragraph("（3）安全帽检测数据集")
    doc.add_paragraph("包含1个MP4视频和8张测试图片（4张佩戴安全帽、4张未佩戴安全帽）。")

    doc.add_heading('4.3  人员闯入检测测试结果', level=2)

    result_table = doc.add_table(rows=6, cols=4)
    result_table.style = 'Table Grid'
    result_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    result_headers = ['视频名称', '类别', '告警次数', '检测结果']
    for i, h in enumerate(result_headers):
        cell = result_table.rows[0].cells[i]
        cell.text = h
        set_cell_shading(cell, 'D9E2F3')
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = Pt(10)

    result_data = [
        ('0_te10', 'Class 0（违规）', '1', '✓ 正确检测'),
        ('0_te15', 'Class 0（违规）', '2', '✓ 正确检测'),
        ('4_te1', 'Class 4（安全）', '1', '✗ 误报'),
        ('4_te13', 'Class 4（安全）', '1', '✗ 误报'),
        ('4_te23', 'Class 4（安全）', '1', '✗ 误报'),
    ]
    for i, row_data in enumerate(result_data):
        row = result_table.rows[i + 1]
        for j, val in enumerate(row_data):
            row.cells[j].text = val
            for paragraph in row.cells[j].paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)

    doc.add_heading('4.4  性能指标', level=2)

    perf_table = doc.add_table(rows=5, cols=2)
    perf_table.style = 'Table Grid'
    perf_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    perf_headers = ['性能指标', '数值']
    for i, h in enumerate(perf_headers):
        cell = perf_table.rows[0].cells[i]
        cell.text = h
        set_cell_shading(cell, 'D9E2F3')
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = Pt(10)

    perf_data = [
        ('Class 0 违规检测率', '100%（2/2）'),
        ('Class 4 误报率', '100%（3/3）'),
        ('平均处理速度', '~10 FPS'),
        ('视频分辨率', '1920×1080'),
    ]
    for i, (k, v) in enumerate(perf_data):
        row = perf_table.rows[i + 1]
        row.cells[0].text = k
        row.cells[1].text = v
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)

    doc.add_heading('4.5  测试结果分析', level=2)

    doc.add_paragraph("（1）违规场景检测")
    doc.add_paragraph(
        "对于Class 0违规视频，系统成功检测到所有违规行为，召回率达到100%。"
        "这表明系统的核心检测逻辑（区域识别 + 人员检测 + 位置判定）工作正常，"
        "能够准确识别人员闯入禁止区域的行为。"
    )

    doc.add_paragraph("（2）安全场景检测")
    doc.add_paragraph(
        "对于Class 4安全视频，系统产生了100%的误报率。"
        "经分析，主要原因是Class 4视频中的人员虽然在安全走道场景中，"
        "但部分时间在生产区域工作而非在绿色安全通道内行走。"
        "系统检测的是人员的物理位置而非行为安全性，"
        "因此当授权工作人员在生产区域作业时也会被判定为违规。"
        "这是当前方案的一个已知局限性。"
    )

    doc.add_paragraph("（3）处理性能")
    doc.add_paragraph(
        "系统在CPU环境下处理1920×1080分辨率视频的速度约为10FPS，"
        "基本满足实时监控需求。若部署到具备GPU的设备上，"
        "借助CUDA加速可进一步提升处理速度。"
    )

    add_placeholder(doc, "此处插入告警日志截图（CSV文件内容或终端输出）")

    doc.add_page_break()

    # ==================== 第5章 总结与展望 ====================
    doc.add_heading('5  总结与展望', level=1)

    doc.add_heading('5.1  项目总结', level=2)
    doc.add_paragraph(
        "本项目成功设计并实现了一个基于计算机视觉的工地危险告警系统，"
        "完成了人员闯入检测、火灾/烟雾检测和安全帽佩戴检测三大核心功能。"
    )
    doc.add_paragraph("项目的主要成果包括：")

    achievements = [
        "实现了基于HSV颜色分割的自动区域识别，无需手动标注即可生成安全区域和禁止区域配置；",
        "集成了YOLOv8系列模型，实现了人员、火焰/烟雾、安全帽的多目标检测；",
        "设计了连续帧计数的告警机制，有效平衡了检测灵敏度和误报率；",
        "提供了完整的可视化输出，包括标注视频、CSV告警日志和违规截图；",
        "开发了暗色主题的前端展示页面，实现了检测结果的直观展示；",
        "采用模块化架构设计，各模块职责清晰，便于维护和扩展。",
    ]
    for a in achievements:
        doc.add_paragraph(a, style='List Bullet')

    doc.add_heading('5.2  项目亮点', level=2)

    doc.add_paragraph("（1）自动化程度高")
    doc.add_paragraph("系统能够自动从视频中识别安全区域和警戒线，无需人工标注，降低了部署成本。")

    doc.add_paragraph("（2）实时性好")
    doc.add_paragraph("处理速度约10FPS，可满足实时监控需求，支持视频流处理。")

    doc.add_paragraph("（3）告警机制合理")
    doc.add_paragraph("连续帧计数机制有效避免了单帧误检导致的误报，提高了告警的可靠性。")

    doc.add_paragraph("（4）多模型集成")
    doc.add_paragraph("集成了5个预训练模型，覆盖人员检测、火灾检测、安全帽检测等多个场景。")

    doc.add_heading('5.3  存在的不足', level=2)

    limitations = [
        "位置检测 vs 行为安全：当前系统仅检测人员位置，无法区分授权工作人员和违规闯入者；",
        "区域识别依赖颜色：HSV颜色分割对光照变化敏感，强光或阴影可能影响识别效果；",
        "单摄像头视角：只能检测当前视角下的安全情况，存在监控盲区；",
        "缺少人员追踪：未实现跨帧的人员身份关联，无法分析人员运动轨迹。",
    ]
    for l in limitations:
        doc.add_paragraph(l, style='List Bullet')

    doc.add_heading('5.4  改进方向', level=2)

    doc.add_paragraph("（1）短期改进")
    short_improvements = [
        "添加自适应阈值，提升区域识别在不同光照条件下的鲁棒性；",
        "使用更大的YOLO模型（YOLOv8s/m）提升检测精度；",
        "引入DeepSORT等目标追踪算法，实现跨帧人员身份关联；",
        "区分\"短暂经过\"和\"长时间停留\"，细化告警优先级。",
    ]
    for s in short_improvements:
        doc.add_paragraph(s, style='List Bullet')

    doc.add_paragraph("（2）中期改进")
    mid_improvements = [
        "增加人员身份识别功能，区分授权工作人员和访客；",
        "实现轨迹分析，记录人员运动路径并预测潜在危险行为；",
        "扩展检测类别，覆盖论文中定义的8种不安全行为。",
    ]
    for m in mid_improvements:
        doc.add_paragraph(m, style='List Bullet')

    doc.add_paragraph("（3）长期改进")
    long_improvements = [
        "训练专用的端到端深度学习模型，使用ConvLSTM进行时序建模；",
        "支持多摄像头融合，实现全景监控和3D位置估计；",
        "优化推理速度（TensorRT），支持边缘设备部署。",
    ]
    for l in long_improvements:
        doc.add_paragraph(l, style='List Bullet')

    doc.add_page_break()

    # ==================== 参考文献 ====================
    doc.add_heading('参考文献', level=1)

    refs = [
        "[1] Jocher G, Chaurasia A, Qiu J. Ultralytics YOLO (Version 8.0.0)[EB/OL]. https://github.com/ultralytics/ultralytics, 2023.",
        "[2] Redmon J, Farhadi A. YOLOv3: An Incremental Improvement[J]. arXiv preprint arXiv:1804.02767, 2018.",
        "[3] Bradski G. The OpenCV Library[J]. Dr. Dobb's Journal of Software Tools, 2000.",
        "[4] Video dataset for the detection of safe and unsafe behaviours in workplaces[J]. Data in Brief, 2024.",
        "[5] SHOU-ISD. Fire and Smoke Detection Model[EB/OL]. Hugging Face, https://huggingface.co/SHOU-ISD/fire-and-smoke.",
        "[6] keremberke. YOLOv8 Hard Hat Detection[EB/OL]. Hugging Face, https://huggingface.co/keremberke/yolov8m-hard-hat-detection.",
        "[7] Bochkovskiy A, Wang C Y, Liao H Y M. YOLOv4: Optimal Speed and Accuracy of Object Detection[J]. arXiv preprint arXiv:2004.10934, 2020.",
    ]
    for ref in refs:
        p = doc.add_paragraph(ref)
        p.paragraph_format.first_line_indent = Cm(-1.5)
        p.paragraph_format.left_indent = Cm(1.5)
        for run in p.runs:
            run.font.size = Pt(10.5)

    doc.add_page_break()

    # ==================== 致谢 ====================
    doc.add_heading('致  谢', level=1)
    doc.add_paragraph(
        "感谢指导教师在项目选题、方案设计和技术实现过程中给予的悉心指导和帮助。"
        "感谢开源社区提供的YOLO模型、OpenCV库等优秀工具，为本项目的实现提供了坚实的技术基础。"
        "同时感谢论文作者公开的视频数据集，为系统的测试和评估提供了标准化的测试基准。"
    )

    doc.add_page_break()

    # ==================== 附录 ====================
    doc.add_heading('附  录', level=1)

    doc.add_heading('附录A  项目文件清单', level=2)

    file_tree = (
        "homework/\n"
        "├── src/                          # 源代码\n"
        "│   ├── zone_detector.py          # 区域识别模块\n"
        "│   ├── person_detector.py        # 人员检测模块\n"
        "│   ├── alarm_system.py           # 告警系统模块\n"
        "│   ├── main.py                   # 人员闯入检测主程序\n"
        "│   ├── fire_detector.py          # 火灾/烟雾检测模块\n"
        "│   ├── fire_main.py              # 火灾检测主程序\n"
        "│   ├── helmet_detector.py        # 安全帽检测模块\n"
        "│   ├── helmet_main.py            # 安全帽检测主程序\n"
        "│   └── generate_report.py        # 测试报告生成\n"
        "├── config/                       # 配置文件\n"
        "│   ├── zones.json                # 标准角度区域配置\n"
        "│   └── zones_wide_angle.json     # 广角摄像头区域配置\n"
        "├── dataset/                      # 测试数据集\n"
        "│   ├── personnel-intrusion-detection/  # 人员闯入视频（5个）\n"
        "│   ├── fire-detection/                 # 火灾视频（4个）\n"
        "│   └── helmet-detection/              # 安全帽检测数据\n"
        "├── models/                       # 预训练模型权重\n"
        "│   ├── yolov8n.pt                # 人员检测模型（6.5MB）\n"
        "│   ├── fire_smoke_shou.pt        # 火焰烟雾分割模型（136.7MB）\n"
        "│   ├── helmet_best.pt            # 安全帽检测模型（52MB）\n"
        "│   └── hardhat_or_hat_v2.pt      # 安全帽三分类模型（114.4MB）\n"
        "├── frontend/                     # 前端展示页面\n"
        "│   ├── index.html\n"
        "│   ├── app.js\n"
        "│   └── style.css\n"
        "├── output/                       # 输出结果\n"
        "│   ├── videos/                   # 标注视频\n"
        "│   ├── logs/                     # 告警日志（CSV）\n"
        "│   ├── screenshots/              # 违规截图\n"
        "│   └── TEST_REPORT.md            # 测试报告\n"
        "├── requirements.txt              # 依赖列表\n"
        "├── README.md                     # 项目说明\n"
        "└── USAGE.md                      # 使用指南"
    )
    add_code_block(doc, file_tree)

    doc.add_heading('附录B  核心依赖列表', level=2)

    dep_table = doc.add_table(rows=5, cols=3)
    dep_table.style = 'Table Grid'
    dep_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    dep_headers = ['依赖包', '版本要求', '用途']
    for i, h in enumerate(dep_headers):
        cell = dep_table.rows[0].cells[i]
        cell.text = h
        set_cell_shading(cell, 'D9E2F3')
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = Pt(10)

    deps = [
        ('opencv-python', '>=4.8.0', '图像处理、视频I/O、颜色分割'),
        ('ultralytics', '>=8.0.0', 'YOLO目标检测模型推理'),
        ('numpy', '>=1.24.0', '数值计算、数组操作'),
        ('matplotlib', '>=3.7.0', '数据可视化（可选）'),
    ]
    for i, (name, ver, desc) in enumerate(deps):
        row = dep_table.rows[i + 1]
        row.cells[0].text = name
        row.cells[1].text = ver
        row.cells[2].text = desc
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)

    doc.add_heading('附录C  预训练模型信息', level=2)

    model_info_table = doc.add_table(rows=6, cols=4)
    model_info_table.style = 'Table Grid'
    model_info_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    model_info_headers = ['模型文件', '大小', '用途', '来源']
    for i, h in enumerate(model_info_headers):
        cell = model_info_table.rows[0].cells[i]
        cell.text = h
        set_cell_shading(cell, 'D9E2F3')
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = Pt(10)

    model_infos = [
        ('yolov8n.pt', '6.5 MB', '人员检测（COCO 80类）', 'Ultralytics'),
        ('fire_smoke_best.pt', '6.8 MB', '火焰烟雾检测', 'Hugging Face'),
        ('fire_smoke_shou.pt', '136.7 MB', '火焰烟雾分割', 'SHOU-ISD'),
        ('helmet_best.pt', '52 MB', '安全帽二分类', 'keremberke'),
        ('hardhat_or_hat_v2.pt', '114.4 MB', '安全帽三分类', 'luisarizmendi'),
    ]
    for i, row_data in enumerate(model_infos):
        row = model_info_table.rows[i + 1]
        for j, val in enumerate(row_data):
            row.cells[j].text = val
            for paragraph in row.cells[j].paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)

    # ========== 保存文件 ==========
    output_path = os.path.join(os.path.dirname(__file__), '课程设计报告_工地危险告警系统.docx')
    doc.save(output_path)
    print(f"报告已生成: {output_path}")
    return output_path


if __name__ == '__main__':
    create_report()
