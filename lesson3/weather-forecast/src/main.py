
import flet as ft
import requests

AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"


def get_area_list():
    response = requests.get(AREA_URL, timeout=10)
    response.raise_for_status()
    return response.json()


def main(page: ft.Page):
    page.title = "天気予報アプリ"

    data = get_area_list()

    for code, area in data["offices"].items():
        page.add(
            ft.Text(f"{area['name']}：{code}")
        )

if __name__ == "__main__":
    ft.run(main)
