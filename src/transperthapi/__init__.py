import uvicorn

from transperthapi.train_api import app


def main():
    uvicorn.run(app, host="127.0.0.1", port=8000)
