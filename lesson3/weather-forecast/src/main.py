
import flet as ft
import requests
from pathlib import Path


# フォルダのパス
BASE_DIR = Path(__file__).resolve().parent.parent
WEATHER_DIR = BASE_DIR / "weather"


# 気象庁API
AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/"


# 地域一覧を取得
def get_area_list():
    response = requests.get(AREA_URL, timeout=10)
    response.raise_for_status()
    return response.json()


# 天気予報を取得
def get_weather(area_code):
    response = requests.get(
        f"{FORECAST_URL}{area_code}.json",
        timeout=10
    )
    response.raise_for_status()
    return response.json()


# 天気予報を画面に表示
def show_forecast(page, forecast_view, area_code, area_name):

    forecast_view.controls.clear()

    forecast_view.controls.append(
        ft.Text(
            f"{area_name}の天気予報",
            size=25,
            weight=ft.FontWeight.BOLD
        )
    )

    try:
        data = get_weather(area_code)
        forecast = data[0]

        forecast_view.controls.append(
            ft.Text(f"発表日時：{forecast['reportDatetime']}")
        )

        time_series = forecast["timeSeries"]

        # 天気コードを含む時系列データを取得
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

            forecast_view.controls.append(
                ft.Text(
                    sub_area_name,
                    size=20,
                    weight=ft.FontWeight.BOLD
                )
            )

            for index, (date, weather_code) in enumerate(
                zip(time_list, weather_codes)
            ):

                if index < len(weathers):
                    weather_name = weathers[index]
                else:
                    weather_name = "天気情報なし"

                card_controls = [
                    ft.Text(date),
                    ft.Text(
                        weather_name,
                        size=18,
                        weight=ft.FontWeight.BOLD
                    ),
                    ft.Text(
                        f"天気コード：{weather_code}",
                        size=12
                    )
                ]

                # 画像ファイルの存在を確認
                icon_path = WEATHER_DIR / f"{weather_code}.svg"

                if icon_path.exists():
                    card_controls.append(
                        ft.Image(
                            src=f"weather/{weather_code}.svg",
                            width=80,
                            height=80,
                            fit="contain"
                        )
                    )
                else:
                    card_controls.append(
                        ft.Text("天気アイコンがありません")
                    )

                forecast_view.controls.append(
                    ft.Card(
                        content=ft.Container(
                            padding=15,
                            content=ft.Column(
                                controls=card_controls,
                                spacing=8
                            )
                        )
                    )
                )

        page.update()

    except (
        requests.RequestException,
        KeyError,
        IndexError,
        StopIteration,
        TypeError
    ) as error:

        forecast_view.controls.clear()
        forecast_view.controls.append(
            ft.Text(f"天気予報の取得に失敗しました：{error}")
        )

        page.update()


# 地域一覧を作成
def create_area_list(data, page, forecast_view):

    controls = []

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


# アプリ本体
def main(page: ft.Page):

    page.title = "天気予報アプリ"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT

    title = ft.Text(
        "天気予報アプリ",
        size=30,
        weight=ft.FontWeight.BOLD
    )

    # 天気予報表示欄
    forecast_view = ft.ListView(
        expand=True,
        spacing=10,
        controls=[
            ft.Text("地域を選択してください")
        ]
    )

    try:
        # 地域一覧を取得
        area_data = get_area_list()

        # 地域一覧を作成
        area_list = create_area_list(
            area_data,
            page,
            forecast_view
        )

        # 地域一覧のスクロール欄
        area_view = ft.ListView(
            expand=True,
            spacing=5,
            controls=area_list
        )

        # 画面表示
        page.add(
            title,
            ft.Divider(),
            ft.ResponsiveRow(
                expand=True,
                controls=[
                    ft.Container(
                        expand=True,
                        content=ft.Column(
                            expand=True,
                            controls=[
                                ft.Text(
                                    "地域一覧",
                                    size=20,
                                    weight=ft.FontWeight.BOLD
                                ),
                                area_view
                            ]
                        ),
                        col={"sm": 12, "md": 4}
                    ),

                    ft.Container(
                        expand=True,
                        content=forecast_view,
                        col={"sm": 12, "md": 8}
                    )
                ],
                spacing=15
            )
        )

    except requests.RequestException as error:
        page.add(
            ft.Text(
                f"地域一覧の取得に失敗しました：{error}"
            )
        )


if __name__ == "__main__":
    ft.run(
        main,
        assets_dir=str(BASE_DIR)
    )
