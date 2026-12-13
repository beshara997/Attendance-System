import uvicorn

if __name__ == "__main__":
    # 127.0.0.1 = اللاب بس. (هنغيرها لـ 0.0.0.0 لما نحتاج الموبايلات تفتح الفورم)
    uvicorn.run("server.app:app", host="127.0.0.1", port=8000)
