we have 
1. main code 
we have 5 files
1. attendance : log the student in
2. camera     : recives the videos and frames
3. config     : settings and project's paths
4. main       : outside of everything
5. recognizer : detect and recognize faces


2. folders services the system
    1. folder for 
        1. known for known students and log them in 
        2. unknown for unknown students, ``need a form to register him``
    2. dataset has folders for each student, each folder has images and info bout ``edit: replace photos with videos(green face)``
    3. logs: the history of the events and misteks occurs when the system running
    4. test: some images for test no more
    5. models: for models the system use ``using pretrained model``


3. README.md file

4. Project life cycle :

                 main.py
                    |
                    v
              setup_logging()
                    |
                    v
                load_model()
                    |
                    v
                load_known()
                    |
                    v
             Attendance(...)
                    |
                    v
             run_camera()
                    |
                    v
              LatestFrame
                    |
                    v
              Recognizer
                    |
                    v
             Detect Faces
                    |
                    v
           Generate Embeddings
                    |
                    v
           Identify Known Faces
                    |
                    v
            Attendance Update
                    |
                    v
             Save attendance.csv