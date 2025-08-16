from flask import Flask, render_template, request, jsonify
import random
import os

app = Flask(__name__)

# Вопросы для анкеты
questions = [
    {
        "id": 1,
        "question": "Скажи как ты сильно любишь ловить форель?",
        "options": ["Очень сильно!", "Жесть как люблю", "Жить не могу без рыбалки"],
        "comments": {
            "Очень сильно!": "Ну ты дэбил... 🤦‍♂️",
            "Жесть как люблю": "Ну ты конченый.. 😵",
            "Жить не могу без рыбалки": "Тебе бы полечиться.. 🏥"
        }
    },
    {
        "id": 2,
        "question": "Ответь на что ты готов ради рыбалки?",
        "options": ["Готов не пить неделю", "Готов отказаться от женщины на неделю", "Готов поехать один без друзей"],
        "comments": {
            "Готов не пить неделю": "Ну точно к врачу тебе. 🚑",
            "Готов отказаться от женщины на неделю": "Вот долбануть бы тебя об стену.. 💥",
            "Готов поехать один без друзей": "Ля ты крыса! 🐀"
        }
    },
    {
        "id": 3,
        "question": "Ты был вчера на рыбалке?",
        "options": ["Да", "Нет"],
        "comments": {
            "Да": "🤦‍♂️",
            "Нет": "🤷‍♂️"
        }
    },
    {
        "id": 4,
        "question": "Ты Олег?",
        "options": ["Да", "Нет"],
        "comments": {
            "Да": "Привет, Олег! 👋",
            "Нет": "Значит ты Паша! 👋"
        }
    }
]

@app.route('/')
def index():
    return render_template('index.html', questions=questions)

@app.route('/get_comment', methods=['POST'])
def get_comment():
    data = request.get_json()
    question_id = data.get('question_id')
    selected_option = data.get('selected_option')
    
    # Находим вопрос и комментарий
    for question in questions:
        if question['id'] == question_id:
            comment = question['comments'].get(selected_option, "Интересный выбор! 🤔")
            return jsonify({'comment': comment})
    
    return jsonify({'comment': 'Что-то пошло не так! 😅'})

@app.route('/get_question_4', methods=['POST'])
def get_question_4():
    data = request.get_json()
    answer_3 = data.get('answer_3')
    
    if answer_3 == "Нет":
        question_text = "Ты Олег?"
    else:
        question_text = "Ты Паша?"
    
    return jsonify({'question': question_text})

@app.route('/get_final_result')
def get_final_result():
    # Генерируем случайный финальный результат
    results = [
        "Ты - настоящий рыболов! Форель твоя страсть! 🐟",
        "Ты - душа рыболовной компании! Всегда знаешь где клевать! 🎣",
        "Ты - мудрый рыбак! Твои советы бесценны! 🧙‍♂️",
        "Ты - прирожденный рыболов! За тобой пойдут на любую реку! 👑",
        "Ты - загадочная натура! В тебе есть что-то особенное! ✨",
        "Ты - надежный напарник на рыбалке! На тебя можно положиться! 🤝",
        "Ты - искатель приключений! Рыбалка с тобой никогда не скучна! 🗺️",
        "Ты - мастер рыбной ловли! Форель боится тебя! 🎯"
    ]
    
    return jsonify({'result': random.choice(results)})

if __name__ == '__main__':
    # Определяем порт для продакшн или разработки
    port = int(os.environ.get('PORT', 8080))
    
    # Для продакшн используем 0.0.0.0, для разработки 127.0.0.1
    host = '0.0.0.0' if os.environ.get('FLASK_ENV') == 'production' else '127.0.0.1'
    debug = os.environ.get('FLASK_ENV') != 'production'
    
    print("🚀 Запуск приложения 'Озеро Форели'...")
    print(f"🌐 Откройте браузер и перейдите по адресу: http://{host}:{port}")
    print("⏹️  Для остановки нажмите Ctrl+C")
    
    app.run(debug=debug, host=host, port=port)
