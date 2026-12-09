from pathlib import Path
import re
import time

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

# area.json の地域コードと、予報JSONのファイル名が異なる地域
FORECAST_CODE_OVERRIDES = {
    "014030": "014100",  # 十勝地方は釧路・根室地方と同じ予報JSON
    "460040": "460100",  # 奄美地方は鹿児島県の予報JSON
}


# =====================================
# 気象庁API
# =====================================

def get_json(url):
    """一時的な通信エラーや気象庁側のエラーを再試行してJSONを取得する。"""
    retryable_statuses = {429, 500, 502, 503, 504}
    last_error = None

    for attempt in range(3):
        try:
            response = requests.get(url, timeout=(5, 15))
            response.raise_for_status()
            return response.json()
        except requests.HTTPError as error:
            last_error = error
            status = error.response.status_code if error.response is not None else None
            if status not in retryable_statuses:
                raise
        except (requests.ConnectionError, requests.Timeout, ValueError) as error:
            last_error = error

        if attempt < 2:
            time.sleep(0.5 * (attempt + 1))

    raise last_error


def get_area_list():
    return get_json(AREA_URL)


def get_weather(area_code):
    forecast_code = FORECAST_CODE_OVERRIDES.get(area_code, area_code)
    data = get_json(f"{FORECAST_URL}{forecast_code}.json")
    if not isinstance(data, list) or not data or "timeSeries" not in data[0]:
        raise ValueError(f"予報データの形式が想定と異なります（地域コード: {area_code}）")
    return data


# =====================================
# 天気アイコン（SVG対応）
# =====================================

def find_weather_icon_src(weather_code):
    """天気コードと同じローカルSVGを使い、無い場合は気象庁のSVGを使う。"""
    code = str(weather_code)

    if (WEATHER_DIR / f"{code}.svg").is_file():
        return f"weather/{code}.svg"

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
                    color="#9BB5D8",
                ),
            )
        ]
    )


def compact_weather_name(weather_name):
    """予報文から天気の種類だけを抜き出し、矢印でつなぐ。"""
    patterns = (
        (r"晴れ|晴", "晴"),
        (r"くもり|曇り|曇", "曇"),
        (r"雨", "雨"),
        (r"雪", "雪"),
    )
    matches = []
    for match in re.finditer("|".join(pattern for pattern, _ in patterns), weather_name):
        value = next(
            label for pattern, label in patterns
            if re.fullmatch(pattern, match.group())
        )
        if not matches or matches[-1] != value:
            matches.append(value)
    return "→".join(matches) if matches else "—"


def find_daily_temperatures(data, weather_area, weather_area_index, weather_area_count, date):
    """短期予報と週間予報から、日付に対応する最高・最低気温を探す。"""
    target_day = date[:10]

    def matching_area(temperature_areas):
        area_code = weather_area.get("area", {}).get("code")
        match = next(
            (area for area in temperature_areas
             if area.get("area", {}).get("code") == area_code),
            None,
        )
        if match is not None:
            return match
        if not temperature_areas:
            return None
        if len(temperature_areas) == weather_area_count:
            return temperature_areas[weather_area_index]
        if len(temperature_areas) == 1:
            return temperature_areas[0]
        # 気温エリア数が異なる地域は、並び順に対応する代表地点を使う。
        mapped_index = round(
            weather_area_index * (len(temperature_areas) - 1)
            / max(weather_area_count - 1, 1)
        )
        return temperature_areas[mapped_index]

    high = low = None

    # 今日・明日の気温（timeDefines の09時が最高、00時が最低）
    if data:
        short_series = next(
            (
                series for series in data[0].get("timeSeries", [])
                if any("temps" in area for area in series.get("areas", []))
            ),
            None,
        )
        if short_series is not None:
            temperature_area = matching_area(short_series.get("areas", []))
            if temperature_area is not None:
                values = temperature_area.get("temps", [])
                for time_define, value in zip(short_series.get("timeDefines", []), values):
                    if time_define[:10] != target_day or value == "":
                        continue
                    if time_define[11:13] == "09":
                        high = value
                    elif time_define[11:13] == "00":
                        low = value

    if high is not None and low is not None:
        return high, low

    # 週間予報（明日以降）で、短期予報にない値を補う。
    if len(data) < 2:
        return high, low
    temperature_series = next(
        (
            series for series in data[1].get("timeSeries", [])
            if any(
                "tempsMax" in area or "tempsMin" in area
                for area in series.get("areas", [])
            )
        ),
        None,
    )
    if temperature_series is None:
        return high, low

    date_index = next(
        (i for i, value in enumerate(temperature_series.get("timeDefines", []))
         if value[:10] == target_day),
        None,
    )
    if date_index is None:
        return high, low

    temperature_area = matching_area(temperature_series.get("areas", []))
    if temperature_area is None:
        return high, low

    def value_for(key):
        values = temperature_area.get(key, [])
        if date_index >= len(values) or values[date_index] == "":
            return None
        return values[date_index]

    return high or value_for("tempsMax"), low or value_for("tempsMin")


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

        weather_areas = weather_series["areas"]
        for area_index, area in enumerate(weather_areas):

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
                high, low = find_daily_temperatures(
                    data, area, area_index, len(weather_areas), date
                )
                high_text = f"最高 {high}°" if high is not None else "最高 --°"
                low_text = f"最低 {low}°" if low is not None else "最低 --°"
                temperature_text = f"{high_text}  /  {low_text}"
                icon_code = (
                    "215"
                    if compact_weather_name(weather_name) == "曇→雪"
                    else weather_code
                )

                card_controls = [
                    ft.Text(date[5:10].replace("-", "/") if len(date) >= 10 else date,
                            size=13, weight=ft.FontWeight.BOLD, color="#718096"),
                    weather_image(icon_code),
                    ft.Text(compact_weather_name(weather_name), size=16, weight=ft.FontWeight.BOLD,
                            color="#26364A", text_align=ft.TextAlign.CENTER),
                ]
                card_controls.append(
                    ft.Text(temperature_text, size=12, color="#718096", text_align=ft.TextAlign.CENTER)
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
                            controls=card_controls,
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
