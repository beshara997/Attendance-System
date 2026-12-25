أولًا: ما الذي نريد بناءه؟
نريد نظامًا يستقبل فيديو من كاميرا، ويستطيع:
1. اكتشاف الوجوه الموجودة في الصورة.
2. استخراج بصمة رقمية لكل وجه.
3. مقارنة البصمة ببيانات الطلاب المسجلين.
4. تحديد هوية الطالب إذا كانت المطابقة موثوقة.
5. اعتبار الوجه مجهولًا إذا لم تتحقق شروط المطابقة.
6. متابعة الأشخاص المجهولين وتجميع صورهم دون تكرار غير ضروري.
لاحظ أن هناك فرقًا بين عمليتين:
- Face Detection: أين توجد الوجوه في الصورة؟
- Face Recognition: وجه مين الموجود في الصورة؟
اكتشاف الوجه لا يعني معرفة صاحبه








Attendance-System/
│
├── main/
│   │
│   ├── recognition/
│   │   ├── __init__.py
│   │   ├── camera/
│   │   │   ├── __init__.py
│   │   │   └── stream.py
│   │   │
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── insightface_model.py
│   │   │   └── face_recognizer.py
│   │   │
│   │   ├── matching/
│   │   │   ├── __init__.py
│   │   │   └── similarity.py
│   │   │
│   │   ├── dataset/
│   │   │   ├── loader.py
│   │   │   └── embeddings.py
│   │   │
│   │   ├── unknown/
│   │   │   └── unknown_manager.py
│   │   │
│   │   └── config.py
│   │
│   ├── monitoring/
│   │   └── ...
│   │
│   ├── quiz/
│   │   └── ...
│   │
│   ├── database/
│   │   ├── __init__.py
│   │   ├── db.py
│   │   └── schema.sql
│   │
│   ├── server/
│   │   └── ...
│   │
│   ├── web/
│   │   └── ...
│   │
│   └── main.py
│
├── tests/
│   ├── recognition/
│   ├── monitoring/
│   └── quiz/
│
├── data/
│   ├── recognition/
│   │   ├── students/
│   │   └── unknown/
│   │
│   └── database/
│
├── logs/
│
├── docs/
│
├── requirements.txt
├── .gitignore
└── README.md