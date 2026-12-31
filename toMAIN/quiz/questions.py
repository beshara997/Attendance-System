from database.database import connect

QUESTIONS = [
    (1, "essay",
     "What is overfitting?",
     "Overfitting is when a model memorizes the training data, "
     "so it performs poorly on new data. Regularization helps reduce it.",
     "memorizes training data (2), poor on new data (2), one solution (1)",
     None, 5),
     (2, "essay",
          "Why do we split data into training and test sets?",
          "The model learns from the training set, and the test set measures "
          "how well it generalizes to unseen data.",
          "training set is used for learning (2), test set is unseen data (1), "
          "measures generalization (2)",
          None, 5),
         
         (3, "essay",
          "What is the role of an activation function in a neural network?",
          "It adds non-linearity, so the network can learn complex patterns. "
          "ReLU is an example.",
          "adds non-linearity (3), enables learning complex patterns (1), "
          "names a specific activation function such as ReLU, Sigmoid or Tanh (1)",
          None, 5),
    (4, "code",
     "Write a function accuracy(y_true, y_pred) that returns the fraction "
     "of correct predictions.",
     "def accuracy(y_true, y_pred):\n"
     "    return sum(t == p for t, p in zip(y_true, y_pred)) / len(y_true)",
     "passes all tests (4), clean and readable code (1)",
     '[{"args": [[1, 0, 1], [1, 0, 1]], "expected": 1.0},'
     ' {"args": [[1, 0, 1, 0], [1, 1, 1, 1]], "expected": 0.5},'
     ' {"args": [[0, 0], [1, 1]], "expected": 0.0}]',
     5),
]

conn = connect()
with conn:
    conn.executemany(
        "INSERT INTO quiz_questions VALUES (?, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT (id) DO UPDATE SET type=excluded.type, "
        "question=excluded.question, model_answer=excluded.model_answer, "
        "rubric=excluded.rubric, test_cases=excluded.test_cases, "
        "max_score=excluded.max_score",
        QUESTIONS,
    )
    
print(conn.execute("SELECT id, type, question FROM quiz_questions").fetchall())
conn.close()