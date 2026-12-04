import uvicorn

from gange.app.conf import settings


def main():
    uvicorn.run("gange.app.app:app", host=settings.app_host, port=settings.app_port, reload=True)
if __name__ == "__main__":
    main()