
import flet as ft
import requests


# API URL
AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"


# 地域一覧を取得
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


# 天気予報を画面に表示
def show_forecast(page, forecast_view, area_code, area_name):

    try:
        data = get_weather(area_code)

        forecast = data[0]
        time_series = forecast["timeSeries"]

        forecast_view.controls.clear()

        forecast_view.controls.append(
            ft.Text(
                f"{area_name}の天気予報",
                size=25,
                weight=ft.FontWeight.BOLD
            )
        )

        forecast_view.controls.append(
            ft.Text(
                f"発表日時：{forecast['reportDatetime']}"
            )
        )

        # 天気情報の取得
        weather_series = next(
            series for series in time_series
            if any(
                "weathers" in area
                for area in series.get("areas", [])
            )
        )

        for area in weather_series["areas"]:

            area_info = area["area"]
            weather_list = area.get("weathers", [])
            time_list = weather_series["timeDefines"]

            forecast_view.controls.append(
                ft.Text(
                    area_info["name"],
                    size=20,
                    weight=ft.FontWeight.BOLD
                )
            )

            for date, weather in zip(time_list, weather_list):

                forecast_view.controls.append(
                    ft.Card(
                        content=ft.Container(
                            padding=15,
                            content=ft.Column(
                                controls=[
                                    ft.Text(date),
                                    ft.Text(weather, size=18)
                                ]
                            )
                        )
                    )
                )

        page.update()

    except (requests.RequestException, KeyError, IndexError, StopIteration, TypeError) as error:

        forecast_view.controls.clear()

        forecast_view.controls.append(
            ft.Text(f"取得エラー：{error}")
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

    # タイトル
    title = ft.Text(
        "天気予報アプリ",
        size=30,
        weight=ft.FontWeight.BOLD
    )

    # 天気予報表示欄
    forecast_view = ft.Column(
        controls=[
            ft.Text("地域を選択してください")
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO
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

        # 画面表示
        page.add(
            title,
            ft.Divider(),
            ft.ResponsiveRow(
                controls=[
                    ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Text(
                                    "地域一覧",
                                    size=20,
                                    weight=ft.FontWeight.BOLD
                                ),
                                ft.Column(
                                    controls=area_list,
                                    scroll=ft.ScrollMode.AUTO
                                )
                            ]
                        ),
                        col={"sm": 12, "md": 4}
                    ),

                    ft.Container(
                        content=forecast_view,
                        col={"sm": 12, "md": 8}
                    )
                ],
                spacing=15
            )
        )

    except requests.RequestException as error:

        page.add(
            ft.Text(f"地域一覧の取得に失敗しました：{error}")
        )


ft.run(main)
