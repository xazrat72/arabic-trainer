from flask import Flask, render_template_string, request, jsonify
import random
import json
import os

app = Flask(__name__)
PROGRESS_FILE = "progress.json"

def load_progress():
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, 'r') as f:
            return json.load(f)
    return {'best_score': 0, 'total_correct': 0, 'total_attempts': 0}

def save_progress(progress):
    with open(PROGRESS_FILE, 'w') as f:
        json.dump(progress, f, indent=2)

progress = load_progress()

alphabet = {
    "ا": "Алиф", "ب": "Ба", "ت": "Та", "ث": "Са",
    "ج": "Джим", "ح": "Ха", "خ": "Ха", "د": "Даль",
    "ذ": "Заль", "ر": "Ра", "ز": "За", "س": "Син",
    "ش": "Шин", "ص": "Сад", "ض": "Дад", "ط": "Та",
    "ظ": "За", "ع": "Айн", "غ": "Гайн", "ف": "Фа",
    "ق": "Каф", "ك": "Кяф", "ل": "Лям", "م": "Мим",
    "ن": "Нун", "ه": "Ха", "و": "Вав", "ي": "Йа"
}

questions = list(alphabet.items())
random.shuffle(questions)
current_index = 0
score = 0
total_questions = len(questions)

HTML = '''
<!DOCTYPE html>
<html>
<head>
    <title>Арабский тренажёр</title>
    <meta name="viewport" content="width=device-width, initial-scale=1, user-scalable=no">
    <style>
        * { touch-action: manipulation; }
        body { font-family: Arial; text-align: center; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); margin: 0; padding: 20px; }
        .container { background: white; max-width: 500px; margin: auto; padding: 20px; border-radius: 30px; }
        h1 { font-size: 22px; margin: 0 0 10px 0; }
        .stats { display: flex; justify-content: space-between; margin: 15px 0; padding: 10px; background: #f8f9fa; border-radius: 15px; }
        .stat { text-align: center; }
        .stat-value { font-size: 22px; font-weight: bold; color: #667eea; }
        .stat-label { font-size: 11px; color: #666; }
        .target-box { background: #f0f0f0; padding: 20px; border-radius: 20px; margin: 15px 0; border: 3px solid #667eea; }
        .target-letter { font-size: 70px; display: inline-block; margin: 0 20px; }
        .sound-btn { background: #667eea; color: white; border: none; border-radius: 50%; width: 44px; height: 44px; font-size: 20px; cursor: pointer; vertical-align: middle; }
        .score { font-size: 18px; color: #667eea; font-weight: bold; margin: 10px 0; }
        canvas { border: 3px solid #333; border-radius: 10px; background: white; cursor: pointer; width: 100%; max-width: 350px; height: auto; margin: 10px auto; display: block; }
        button { font-size: 16px; padding: 10px 20px; margin: 5px; border: none; border-radius: 15px; cursor: pointer; font-weight: bold; }
        .clear-btn { background: #ff6b6b; color: white; }
        .correct-btn { background: #51cf66; color: white; }
        .wrong-btn { background: #ff6b6b; color: white; }
        .reset-btn { background: #ffc107; color: #333; }
        .result { font-size: 18px; margin-top: 15px; padding: 10px; border-radius: 15px; }
        .correct { background: #d4edda; color: #155724; }
        .wrong { background: #f8d7da; color: #721c24; }
        .info { font-size: 12px; color: #666; margin-top: 15px; }
        .button-group { margin: 10px 0; }
    </style>
</head>
<body>
    <div class="container">
        <h1>✍️ Напиши арабскую букву</h1>
        <div class="stats">
            <div class="stat">
                <div class="stat-value" id="bestScore">{{ best_score }}</div>
                <div class="stat-label">Лучший счёт</div>
            </div>
            <div class="stat">
                <div class="stat-value">{{ total_correct }}</div>
                <div class="stat-label">Всего правильных</div>
            </div>
            <div class="stat">
                <div class="stat-value" id="accuracy">{{ accuracy }}%</div>
                <div class="stat-label">Точность</div>
            </div>
        </div>
        <div class="target-box">
            <div>🎯 Буква:</div>
            <span class="target-letter">{{ letter }}</span>
            <button class="sound-btn" onclick="speakLetter('{{ correct_answer }}')">🔊</button>
            <div>📖 Чтение: {{ correct_answer }}</div>
        </div>
        <div class="score">🏆 Счёт в игре: {{ score }} / {{ total }}</div>
        <canvas id="canvas" width="350" height="350"></canvas>
        <div class="button-group">
            <button class="clear-btn" onclick="clearCanvas()">🗑️ Очистить</button>
        </div>
        <div class="button-group">
            <button class="correct-btn" onclick="markCorrect()">✅ Я написал правильно</button>
            <button class="wrong-btn" onclick="markWrong()">❌ Я написал неправильно</button>
        </div>
        <div class="button-group">
            <button class="reset-btn" onclick="resetStats()">🔄 Сбросить статистику</button>
        </div>
        <div id="result" class="result"></div>
        <div class="info">👉 Нарисуй букву пальцем, затем честно оцени себя</div>
    </div>
    <script>
        const canvas = document.getElementById('canvas');
        const ctx = canvas.getContext('2d');
        let drawing = false;
        let speechSynth = window.speechSynthesis;
        ctx.strokeStyle = '#333';
        ctx.lineWidth = 14;
        ctx.lineCap = 'round';
        function getCoords(e) {
            const rect = canvas.getBoundingClientRect();
            const scaleX = canvas.width / rect.width;
            const scaleY = canvas.height / rect.height;
            let clientX, clientY;
            if (e.touches) {
                clientX = e.touches[0].clientX;
                clientY = e.touches[0].clientY;
            } else {
                clientX = e.clientX;
                clientY = e.clientY;
            }
            let x = (clientX - rect.left) * scaleX;
            let y = (clientY - rect.top) * scaleY;
            return { x: Math.max(0, Math.min(canvas.width, x)), y: Math.max(0, Math.min(canvas.height, y)) };
        }
        function startDrawing(e) {
            drawing = true;
            const { x, y } = getCoords(e);
            ctx.beginPath();
            ctx.moveTo(x, y);
            ctx.lineTo(x, y);
            ctx.stroke();
            e.preventDefault();
        }
        function draw(e) {
            if (!drawing) return;
            const { x, y } = getCoords(e);
            ctx.lineTo(x, y);
            ctx.stroke();
            ctx.beginPath();
            ctx.moveTo(x, y);
            e.preventDefault();
        }
        function stopDrawing() {
            drawing = false;
            ctx.beginPath();
        }
        canvas.addEventListener('mousedown', startDrawing);
        canvas.addEventListener('mousemove', draw);
        canvas.addEventListener('mouseup', stopDrawing);
        canvas.addEventListener('touchstart', startDrawing);
        canvas.addEventListener('touchmove', draw);
        canvas.addEventListener('touchend', stopDrawing);
        function clearCanvas() {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            ctx.fillStyle = 'white';
            ctx.fillRect(0, 0, canvas.width, canvas.height);
            document.getElementById('result').innerHTML = '';
            document.getElementById('result').className = 'result';
        }
        clearCanvas();
        let canAnswer = true;
        function speakLetter(letter) {
            const utterance = new SpeechSynthesisUtterance(letter);
            utterance.lang = 'ru-RU';
            utterance.rate = 0.9;
            speechSynth.cancel();
            speechSynth.speak(utterance);
        }
        function markCorrect() {
            if (!canAnswer) return;
            canAnswer = false;
            fetch('/answer', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ correct: true })
            })
            .then(response => response.json())
            .then(data => {
                document.getElementById('result').innerHTML = '✅ Отлично! +1 очко!';
                document.getElementById('result').className = 'result correct';
                document.querySelector('.score').innerHTML = '🏆 Счёт в игре: ' + data.new_score + ' / ' + data.total;
                document.getElementById('bestScore').innerHTML = data.best_score;
                document.getElementById('accuracy').innerHTML = data.accuracy + '%';
                setTimeout(() => location.reload(), 1500);
            });
        }
        function markWrong() {
            if (!canAnswer) return;
            canAnswer = false;
            fetch('/answer', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ correct: false })
            })
            .then(response => response.json())
            .then(data => {
                document.getElementById('result').innerHTML = '❌ Попробуй ещё раз!';
                document.getElementById('result').className = 'result wrong';
                document.getElementById('accuracy').innerHTML = data.accuracy + '%';
                setTimeout(() => {
                    clearCanvas();
                    canAnswer = true;
                    document.getElementById('result').innerHTML = '';
                }, 2000);
            });
        }
        function resetStats() {
            if (confirm('Сбросить всю статистику?')) {
                fetch('/reset', { method: 'POST' })
                .then(() => location.reload());
            }
        }
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    total_attempts = progress['total_attempts']
    total_correct = progress['total_correct']
    accuracy = round((total_correct / total_attempts * 100) if total_attempts > 0 else 0)
    return render_template_string(HTML, 
        letter=questions[current_index][0],
        correct_answer=questions[current_index][1],
        score=score,
        total=total_questions,
        best_score=progress['best_score'],
        total_correct=total_correct,
        accuracy=accuracy)

@app.route('/answer', methods=['POST'])
def answer():
    global current_index, score, questions, total_questions, progress
    data = request.json
    progress['total_attempts'] += 1
    if data['correct']:
        score += 1
        progress['total_correct'] += 1
        current_index += 1
        if score > progress['best_score']:
            progress['best_score'] = score
        if current_index >= total_questions:
            current_index = 0
            score = 0
            random.shuffle(questions)
    save_progress(progress)
    accuracy = round((progress['total_correct'] / progress['total_attempts'] * 100) if progress['total_attempts'] > 0 else 0)
    return jsonify({
        'new_score': score,
        'total': total_questions,
        'best_score': progress['best_score'],
        'accuracy': accuracy
    })

@app.route('/reset', methods=['POST'])
def reset():
    global progress, score, current_index, questions
    progress = {'best_score': 0, 'total_correct': 0, 'total_attempts': 0}
    save_progress(progress)
    score = 0
    current_index = 0
    random.shuffle(questions)
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    import os
    port = int(os.environ.get("PORT", 3000))
    print("\n🔊 Арабский тренажёр запущен!\n")
    app.run(host='0.0.0.0', port=port, debug=False)
