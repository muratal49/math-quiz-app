from flask import Flask, render_template, request, session, redirect, url_for
import random, time

app = Flask(__name__)
app.secret_key = "supersecret"

@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        username = request.form["username"][:20]
        level = request.form.get("level", "easy")
        mode = request.form.get("mode", "arithmetic")
        time_minutes = request.form.get("time_minutes")
        num_questions = request.form.get("num_questions")

        session["username"] = username
        session["level"] = level
        session["mode"] = mode
        session["start_time"] = time.time()
        session["points"] = 0
        session["count"] = 0
        session["correct"] = 0
        session["total"] = int(num_questions) if num_questions else None
        session["max_time"] = int(time_minutes) * 60 if time_minutes else None
        session["question_times"] = []

        return redirect(url_for("quiz"))
    return render_template("home.html")


def number_range(level):
    if level == "easy": return (1, 12)
    elif level == "medium": return (1, 20)
    else: return (11, 30)


@app.route("/quiz", methods=["GET", "POST"])
def quiz():
    if "username" not in session:
        return redirect(url_for("home"))

    # POST: process previous answer
    if request.method == "POST":
        if "reset" in request.form:
            session.clear()
            return redirect(url_for("home"))

        answer = request.form.get("answer")
        time_left = float(request.form.get("time_left", 0))
        max_time = session.get("question_max_time", 20)
        elapsed = max_time - time_left

        correct_answer = session["correct_answer"]
        session["question_times"].append(elapsed)

        if answer != "___timeout___" and answer.strip() != "":
            try:
                ans = float(answer)
                if abs(ans - correct_answer) < 1e-6:
                    session["correct"] += 1
                    bonus = 0.5 * time_left
                    session["points"] += 10 + bonus
                    feedback = f"✅ Doğru! +{10 + bonus:.1f} puan"
                else:
                    feedback = f"❌ Yanlış. Doğru cevap {correct_answer}"
            except:
                feedback = "⚠️ Geçersiz giriş!"
        else:
            feedback = "⏰ Süre doldu!"

        session["count"] += 1

        # check end conditions
        if (session["total"] and session["count"] >= session["total"]) or \
           (session["max_time"] and (time.time() - session["start_time"]) >= session["max_time"]):
            return redirect(url_for("finish"))

    else:
        feedback = None

    # generate new question
    low, high = number_range(session["level"])
    mode = session.get("mode", "arithmetic")

    if mode == "arithmetic":
        op = random.choice(["+", "-", "x"])
        a, b = random.randint(low, high), random.randint(low, high)
        if op == "+":
            correct = a + b
        elif op == "-":
            correct = a - b
        else:
            correct = a * b
        dice1, dice2, operation = a, b, op

    else:  # solve equation mode
        op = random.choice(["+", "-", "x"])
        x = random.randint(low, high)
        b = random.randint(low, high)
        if op == "+":
            result = x + b
            question = f"x + {b} = {result}"
        elif op == "-":
            result = x - b
            question = f"x - {b} = {result}"
        else:
            result = x * b
            question = f"{b}x = {result}"
        correct = x
        dice1, dice2, operation = question, "", ""

    session["correct_answer"] = correct
    session["question_max_time"] = 20

    return render_template(
        "quiz.html",
        dice1=dice1, dice2=dice2, operation=operation,
        count=session["count"] + 1,
        total=session.get("total", "?"),
        max_time=session["question_max_time"],
        feedback=feedback, points=round(session["points"], 1)
    )


@app.route("/finish")
def finish():
    total = session.get("count", 0)
    correct = session.get("correct", 0)
    points = session.get("points", 0)
    mode = session.get("mode", "arithmetic")
    times = session.get("question_times", [])
    avg_time = round(sum(times) / len(times), 2) if times else 0
    percent = round((correct / total * 100), 1) if total else 0

    result = {
        "name": session.get("username"),
        "points": round(points, 1),
        "correct": correct,
        "total": total,
        "percent": percent,
        "avg_time": avg_time,
        "extra_summary": f"Zorluk: {session.get('level')}",
        "mode": mode
    }
    session.clear()
    return render_template("finish.html", result=result)


if __name__ == "__main__":
    app.run(debug=True)
