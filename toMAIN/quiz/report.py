from database.database import connect

conn = connect()
rows = conn.execute(
    "SELECT s.code, s.name, SUM(a.score), SUM(q.max_score) "
    "FROM quiz_answers a "
    "JOIN students s ON s.id = a.student_id "
    "JOIN quiz_questions q ON q.id = a.question_id "
    "GROUP BY s.id"
).fetchall()
conn.close()

for code, name, score, total in rows:
    print(f"{code} | {name} | {score:.2f}/{total:.0f}")