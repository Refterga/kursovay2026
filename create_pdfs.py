from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors

def create_pdf(filename, title, content_data):
    doc = SimpleDocTemplate(filename, pagesize=A4)
    styles = getSampleStyleSheet()
    
    # Создаем стиль для заголовка
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30,
        alignment=1  # Center
    )
    
    # Стиль для обычного текста
    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=12,
        spaceAfter=12
    )

    story = []
    
    # Заголовок
    story.append(Paragraph(title, title_style))
    story.append(Spacer(1, 12))
    
    for section_title, items in content_data.items():
        # Подзаголовок раздела
        story.append(Paragraph(section_title, styles['Heading2']))
        story.append(Spacer(1, 10))
        
        # Данные для таблицы
        table_data = [['Упражнение', 'Подходы', 'Повторения']]
        for item in items:
            table_data.append(item)
            
        # Таблица
        t = Table(table_data, colWidths=[250, 80, 100])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(t)
        story.append(Spacer(1, 20))

    story.append(Paragraph("FitLife Coursework Project © 2024", normal_style))
    
    doc.build(story)

# Данные для новичков
beginners_data = {
    "День 1 (Ноги + Плечи)": [
        ["Приседания с весом", "3", "12-15"],
        ["Жим ногами", "3", "12"],
        ["Жим гантелей сидя", "3", "12"],
        ["Махи гантелями в стороны", "3", "15"]
    ],
    "День 2 (Спина + Бицепс)": [
        ["Тяга верхнего блока", "3", "12"],
        ["Тяга гантели к поясу", "3", "12"],
        ["Гиперэкстензия", "3", "15"],
        ["Сгибания рук со штангой", "3", "12"]
    ],
    "День 3 (Грудь + Трицепс)": [
        ["Жим штанги лежа", "3", "10-12"],
        ["Разведение гантелей", "3", "12"],
        ["Отжимания на брусьях", "3", "MAX"],
        ["Французский жим", "3", "12"]
    ]
}

# Данные для продвинутых
advanced_data = {
    "День 1 (Тяжелый Низ)": [
        ["Приседания со штангой", "5", "5-8"],
        ["Мертвая тяга", "4", "8"],
        ["Выпады с гантелями", "3", "10 на ногу"],
        ["Икры в тренажере", "4", "15-20"]
    ],
    "День 2 (Тяжелый Верх)": [
        ["Жим лежа", "5", "5-8"],
        ["Тяга штанги в наклоне", "4", "8"],
        ["Армейский жим", "4", "8-10"],
        ["Подтягивания с весом", "3", "8-10"]
    ],
    "День 3 (Объемный тренинг)": [
        ["Жим гантелей под углом", "4", "12"],
        ["Тяга блока к груди", "4", "12"],
        ["Суперсет: Бицепс + Трицепс", "4", "15"],
        ["Махи на дельты", "4", "15-20"]
    ]
}

# Данные для домашних тренировок
home_data = {
    "День 1 (Круговая)": [
        ["Отжимания от пола", "3", "15-20"],
        ["Приседания (свой вес)", "3", "20-25"],
        ["Планка", "3", "45-60 сек"],
        ["Берпи", "3", "10-12"]
    ],
    "День 2 (Пресс и Кардио)": [
        ["Скручивания", "3", "20"],
        ["Велосипед", "3", "20 на сторону"],
        ["Подъем ног лежа", "3", "15"],
        ["Бег на месте", "3", "5 мин"]
    ]
}

# Данные для йоги
yoga_data = {
    "Утро (Пробуждение)": [
        ["Приветствие Солнцу (Сурья Намаскар)", "3 круга", "-"],
        ["Поза Кошки-Коровы", "1 мин", "-"],
        ["Поза Собаки мордой вниз", "30 сек", "-"],
        ["Поза Воина I", "30 сек", "на сторону"]
    ],
    "Вечер (Расслабление)": [
        ["Поза Ребенка", "2 мин", "-"],
        ["Поза Бабочки лежа", "3 мин", "-"],
        ["Скручивания лежа", "1 мин", "на сторону"],
        ["Шавасана", "5-10 мин", "-"]
    ]
}

create_pdf("static/beginners_program.pdf", "FitLife: Programma dlya Novichkov", beginners_data)
create_pdf("static/advanced_program.pdf", "FitLife: Programma dlya Prodvinuytih", advanced_data)
create_pdf("static/home_program.pdf", "FitLife: Domashnie Trenirovki", home_data)
create_pdf("static/yoga_guide.pdf", "FitLife: Gid po Yoge", yoga_data)

print("PDF файлы успешно созданы в папке static!")
