from pathlib import Path

import flet as ft
import requests


# =====================================
# フォルダ設定
# =====================================

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = Path(__file__).resolve().parent / "assets"
WEATHER_DIR = ASSETS_DIR / "weather"

AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/"
ICON_BASE_URL = "https://www.jma.go.jp/bosai/forecast/img/"


# =====================================
# 気象庁API
# =====================================

def get_area_list():
    response = requests.get(AREA_URL, timeout=15)
    response.raise_for_status()
    return response.json()


def get_weather(area_code):
    response = requests.get(
        f"{FORECAST_URL}{area_code}.json",
        timeout=15
    )
    response.raise_for_status()
    return response.json()


# =====================================
# 天気アイコン（SVG対応）
# =====================================

def weather_code_candidates(weather_code):
    """気象庁の天気コードに近い、手元のアイコン候補を返す。"""
    code = str(weather_code)
    candidates = [code]

    if len(code) == 3 and code.isdigit():
        # 111(晴時々曇) などは 101.svg に近い
        candidates.append(str(int(code) - 10).zfill(3))
        candidates.append(code[0] + "0" + code[2])
        candidates.append(code[:2] + "0")
        candidates.append(code[0] + "00")

    unique = []
    for candidate in candidates:
        if candidate not in unique:
            unique.append(candidate)
    return unique


def find_weather_icon_src(weather_code):
    """assets 内の SVG パスを返す。無い場合は気象庁公式SVGのURLを返す。"""
    code = str(weather_code)

    # 1. ローカルの assets/weather/ 内にSVGがあればそれを使う
    for candidate in weather_code_candidates(code):
        if (WEATHER_DIR / f"{candidate}.svg").is_file():
            return f"weather/{candidate}.svg"

    # 2. ローカルに無ければ気象庁のSVG URLを直接使う
    return f"{ICON_BASE_URL}{code}.svg"


def weather_image(weather_code):
    src = find_weather_icon_src(weather_code)

    return ft.Row(
        alignment=ft.MainAxisAlignment.CENTER,
        controls=[
            ft.Image(
                src=src,
                width=112,
                height=84,
                fit=ft.BoxFit.CONTAIN,
                error_content=ft.Icon(
                    ft.Icons.CLOUD,
                    size=75,
                ),
            )
        ]
    )


# =====================================
# 天気予報表示
# =====================================

def show_forecast(page, forecast_view, area_code, area_name):

    forecast_view.controls.clear()

    try:
        data = get_weather(area_code)
        forecast = data[0]
        forecast_view.controls.append(
            ft.Container(
                padding=ft.Padding.only(bottom=8),
                content=ft.Column(
                    spacing=4,
                    controls=[
                        ft.Text(area_name, size=30, weight=ft.FontWeight.BOLD, color="#172B4D"),
                        ft.Text("地域の天気予報", size=14, color="#718096"),
                        ft.Text(f"発表日時  {forecast['reportDatetime']}", size=12, color="#718096"),
                    ],
                ),
            )
        )

        time_series = forecast["timeSeries"]

        weather_series = next(
            series for series in time_series
            if any(
                "weatherCodes" in area
                for area in series.get("areas", [])
            )
        )

        time_list = weather_series["timeDefines"]

        for area in weather_series["areas"]:

            sub_area_name = area["area"]["name"]
            weather_codes = area.get("weatherCodes", [])
            weathers = area.get("weathers", [])
            cards = []

            forecast_view.controls.append(
                ft.Row(
                    spacing=8,
                    controls=[
                        ft.Container(width=4, height=22, bgcolor="#377DFF", border_radius=4),
                        ft.Text(sub_area_name, size=18, weight=ft.FontWeight.BOLD, color="#26364A"),
                    ],
                )
            )

            for index, (date, weather_code) in enumerate(
                zip(time_list, weather_codes)
            ):

                weather_name = (
                    weathers[index]
                    if index < len(weathers)
                    else "天気情報なし"
                )

                cards.append(
                    ft.Container(
                        width=190,
                        padding=16,
                        bgcolor="#FFFFFF",
                        border=ft.Border.all(1, "#E7EDF5"),
                        border_radius=18,
                        content=ft.Column(
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=8,
                            controls=[
                                ft.Text(date[5:10].replace("-", "/") if len(date) >= 10 else date,
                                        size=13, weight=ft.FontWeight.BOLD, color="#718096"),
                                weather_image(weather_code),
                                ft.Text(weather_name, size=16, weight=ft.FontWeight.BOLD,
                                        color="#26364A", text_align=ft.TextAlign.CENTER),
                                ft.Container(
                                    padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                                    bgcolor="#EFF5FF",
                                    border_radius=20,
                                    content=ft.Text(f"天気コード {weather_code}", size=12, color="#377DFF"),
                                ),
                            ],
                        ),
                    )
                )

            forecast_view.controls.append(
                ft.Row(
                    scroll=ft.ScrollMode.AUTO,
                    spacing=12,
                    controls=cards,
                )
            )

        page.update()

    except Exception as error:

        forecast_view.controls.clear()

        forecast_view.controls.append(
            ft.Text(
                f"天気予報の取得に失敗しました：{error}"
            )
        )

        page.update()


# =====================================
# 地域一覧
# =====================================

def create_area_list(data, page, forecast_view):

    controls = []

    if "centers" not in data or "offices" not in data:
        raise ValueError(
            "地域データに centers または offices がありません。"
            f"取得したキー：{list(data.keys())}"
        )

    centers = data["centers"]
    offices = data["offices"]

    for center_code, center in centers.items():

        area_controls = []

        for office_code in center.get("children", []):

            office = offices.get(office_code)

            if office is None:
                continue

            area_name = office["name"]

            area_controls.append(
                ft.ListTile(
                    title=ft.Text(area_name),
                    subtitle=ft.Text(office_code),
                    on_click=lambda e, code=office_code, name=area_name:
                        show_forecast(
                            page,
                            forecast_view,
                            code,
                            name
                        )
                )
            )

        if area_controls:
            controls.append(
                ft.ExpansionTile(
                    title=ft.Text(center["name"]),
                    controls=area_controls
                )
            )

    return controls


# =====================================
# アプリ本体
# =====================================

def main(page: ft.Page):

    page.title = "天気予報アプリ"
    page.padding = 24
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F4F7FB"
    page.theme = ft.Theme(color_scheme_seed="#377DFF")

    # 天気予報欄
    forecast_view = ft.ListView(
        expand=True,
        spacing=14,
        padding=ft.Padding.only(right=8, bottom=20),
        controls=[
            ft.Container(
                expand=True,
                alignment=ft.Alignment(0, 0),
                content=ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=12,
                    controls=[
                        ft.Icon(ft.Icons.CLOUD_OUTLINED, size=54, color="#9BB5D8"),
                        ft.Text("地域を選択してください", size=19, weight=ft.FontWeight.BOLD, color="#26364A"),
                        ft.Text("左の一覧から地域を選ぶと、予報が表示されます。", size=14, color="#718096"),
                    ],
                ),
            )
        ]
    )

    try:
        area_data = get_area_list()

        area_list = create_area_list(
            area_data,
            page,
            forecast_view
        )

        # 地域一覧
        area_view = ft.ListView(
            expand=True,
            spacing=3,
            padding=ft.Padding.only(bottom=12),
            controls=area_list
        )

        page.add(
            ft.Row(
                spacing=14,
                controls=[
                    ft.Container(
                        width=48, height=48, border_radius=15, bgcolor="#377DFF",
                        alignment=ft.Alignment(0, 0),
                        content=ft.Icon(ft.Icons.WB_SUNNY_OUTLINED, color="#FFFFFF", size=27),
                    ),
                    ft.Column(
                        spacing=2,
                        controls=[
                            ft.Text("Weather", size=25, weight=ft.FontWeight.BOLD, color="#172B4D"),
                            ft.Text("日本の天気予報", size=13, color="#718096"),
                        ],
                    ),
                ],
            ),
            ft.Container(height=10),
            ft.Row(
                expand=True,
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Container(
                        width=270,
                        padding=16,
                        bgcolor="#FFFFFF",
                        border=ft.Border.all(1, "#E7EDF5"),
                        border_radius=18,
                        content=ft.Column(
                            expand=True,
                            spacing=12,
                            controls=[
                                ft.Text("地域を選ぶ", size=17, weight=ft.FontWeight.BOLD, color="#26364A"),
                                ft.Text("地方ごとに表示", size=12, color="#8A98AA"),
                                area_view,
                            ],
                        ),
                    ),
                    ft.Container(
                        expand=True,
                        padding=20,
                        bgcolor="#F9FBFE",
                        border=ft.Border.all(1, "#E7EDF5"),
                        border_radius=20,
                        content=forecast_view,
                    ),
                ],
                spacing=18,
            )
        )

    except Exception as error:
        page.add(
            ft.Text(
                f"地域一覧の取得に失敗しました：{error}"
            )
        )


if __name__ == "__main__":
    ft.run(
        main,
        assets_dir=str(ASSETS_DIR)
    )
