
import flet as ft
import requests

AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"


def get_area_list():
    response = requests.get(AREA_URL, timeout=10)
    response.raise_for_status()
    return response.json()


# 天気予報を取得
def get_weather(area_code):
    url = (
        "https://www.jma.go.jp/bosai/forecast/data/"
        f"forecast/{area_code}.json"
    )

    response = requests.get(url, timeout=10)
    response.raise_for_status()

    return response.json()


# アプリ本体
def main(page: ft.Page):

    page.title = "天気予報アプリ"
    page.padding = 20

    page.add(
        ft.Text(
            "天気予報アプリ",
            size=30,
            weight=ft.FontWeight.BOLD
        )
    )

    data = get_area_list()

    for code, area in data["offices"].items():
        page.add(
            ft.Text(f"{area['name']}：{code}")
        )

if __name__ == "__main__":
    ft.run(main)
