from dataclasses import field
import math

import flet as ft


@ft.control
class CalcButton(ft.Button):
    expand: int = field(default_factory=lambda: 1)
    style: ft.ButtonStyle = field(default_factory=lambda: ft.ButtonStyle(padding=0))


@ft.control
class DigitButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.WHITE_24
    color: ft.Colors = ft.Colors.WHITE


@ft.control
class ActionButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.ORANGE
    color: ft.Colors = ft.Colors.WHITE


@ft.control
class ExtraActionButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.BLUE_GREY_100
    color: ft.Colors = ft.Colors.BLACK


@ft.control
class ScActionButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.BLUE_GREY_800
    color: ft.Colors = ft.Colors.WHITE


@ft.control
class CalculatorApp(ft.Container):
    def init(self):
        self.reset()
        self.memory = 0
        self.is_2nd = False
        self.width = 650
        self.bgcolor = ft.Colors.BLACK
        self.border_radius = ft.BorderRadius.all(20)
        self.padding = 20
        self.result = ft.Text(value="0", color=ft.Colors.WHITE, size=20)

        self.content = ft.Column(
            controls=[
                ft.Row(
                    controls=[self.result],
                    alignment=ft.MainAxisAlignment.END,
                ),
                ft.Row(
                    controls=[
                        ScActionButton(content="(", on_click=self.button_clicked),
                        ScActionButton(content=")", on_click=self.button_clicked),
                        ScActionButton(content="mc", on_click=self.button_clicked),
                        ScActionButton(content="m+", on_click=self.button_clicked),
                        ScActionButton(content="m-", on_click=self.button_clicked),
                        ScActionButton(content="mr", on_click=self.button_clicked),
                        ExtraActionButton(content="AC", on_click=self.button_clicked),
                        ExtraActionButton(content="+/-", on_click=self.button_clicked),
                        ExtraActionButton(content="%", on_click=self.button_clicked),
                        ActionButton(content="/", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        ScActionButton(content="2^nd", on_click=self.button_clicked),
                        ScActionButton(content="x^2", on_click=self.button_clicked),
                        ScActionButton(content="x^3", on_click=self.button_clicked),
                        ScActionButton(content="x^y", on_click=self.button_clicked),
                        ScActionButton(content="e^x", on_click=self.button_clicked),
                        ScActionButton(content="10^x", on_click=self.button_clicked),
                        DigitButton(content="7", on_click=self.button_clicked),
                        DigitButton(content="8", on_click=self.button_clicked),
                        DigitButton(content="9", on_click=self.button_clicked),
                        ActionButton(content="*", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        ScActionButton(content="1/x", on_click=self.button_clicked),
                        ScActionButton(content="2√x", on_click=self.button_clicked),
                        ScActionButton(content="3√x", on_click=self.button_clicked),
                        ScActionButton(content="y√x", on_click=self.button_clicked),
                        ScActionButton(content="ln", on_click=self.button_clicked),
                        ScActionButton(content="log10", on_click=self.button_clicked),
                        DigitButton(content="4", on_click=self.button_clicked),
                        DigitButton(content="5", on_click=self.button_clicked),
                        DigitButton(content="6", on_click=self.button_clicked),
                        ActionButton(content="-", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        ScActionButton(content="x!", on_click=self.button_clicked),
                        ScActionButton(content="sin", on_click=self.button_clicked),
                        ScActionButton(content="cos", on_click=self.button_clicked),
                        ScActionButton(content="tan", on_click=self.button_clicked),
                        ScActionButton(content="e", on_click=self.button_clicked),
                        ScActionButton(content="EE", on_click=self.button_clicked),
                        DigitButton(content="1", on_click=self.button_clicked),
                        DigitButton(content="2", on_click=self.button_clicked),
                        DigitButton(content="3", on_click=self.button_clicked),
                        ActionButton(content="+", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        ScActionButton(content="Rand", on_click=self.button_clicked),
                        ScActionButton(content="sinh", on_click=self.button_clicked),
                        ScActionButton(content="cosh", on_click=self.button_clicked),
                        ScActionButton(content="tanh", on_click=self.button_clicked),
                        ScActionButton(content="π", on_click=self.button_clicked),
                        ScActionButton(content="Rad", on_click=self.button_clicked),
                        DigitButton(
                            content="0", expand=2, on_click=self.button_clicked
                        ),
                        DigitButton(content=".", on_click=self.button_clicked),
                        ActionButton(content="=", on_click=self.button_clicked),
                    ]
                ),
            ]
        )

    def button_clicked(self, e):
        data = e.control.content
        print(f"Button clicked with data = {data}")

        try:
            if self.result.value == "Error" or data == "AC":
                self.result.value = "0"
                self.reset()

            elif data in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "."):
                if self.result.value == "0" or self.new_operand:
                    self.result.value = data
                    self.new_operand = False
                else:
                    self.result.value = str(self.result.value) + data

            elif data in ("+", "-", "*", "/", "x^y", "y√x", "EE"):
                self.result.value = self.calculate(
                    self.operand1, float(self.result.value), self.operator
                )
                self.operator = data
                if self.result.value == "Error":
                    self.operand1 = "0"
                else:
                    self.operand1 = float(self.result.value)
                self.new_operand = True

            elif data in ("="):
                self.result.value = self.calculate(
                    self.operand1, float(self.result.value), self.operator
                )
                self.reset()

            elif data in ("%"):
                self.result.value = float(self.result.value) / 100
                self.reset()

            elif data in ("+/-"):
                if float(self.result.value) > 0:
                    self.result.value = "-" + str(self.result.value)

                elif float(self.result.value) < 0:
                    self.result.value = str(
                        self.format_number(abs(float(self.result.value)))
                    )

            elif data in ("2^nd"):
                self.is_2nd = not self.is_2nd
                e.control.bgcolor = (
                    ft.Colors.BLUE_GREY_500 if self.is_2nd else ft.Colors.BLUE_GREY_800
                )

            elif data in ("mc"):
                self.memory = 0

            elif data in ("m+"):
                self.memory += float(self.result.value)
                self.new_operand = True

            elif data in ("m-"):
                self.memory -= float(self.result.value)
                self.new_operand = True

            elif data in ("mr"):
                self.result.value = self.format_number(self.memory)
                self.new_operand = True

            elif data in ("π"):
                self.result.value = self.format_number(math.pi)
                self.new_operand = True

            elif data in ("e"):
                self.result.value = self.format_number(math.e)
                self.new_operand = True

            elif data in ("x^2"):
                self.result.value = self.format_number(
                    math.pow(float(self.result.value), 2)
                )
                self.new_operand = True

            elif data in ("x^3"):
                self.result.value = self.format_number(
                    math.pow(float(self.result.value), 3)
                )
                self.new_operand = True

            elif data in ("e^x"):
                self.result.value = self.format_number(
                    math.exp(float(self.result.value))
                )
                self.new_operand = True

            elif data in ("10^x"):
                self.result.value = self.format_number(
                    math.pow(10, float(self.result.value))
                )
                self.new_operand = True

            elif data in ("1/x"):
                if float(self.result.value) == 0:
                    self.result.value = "Error"
                    self.reset()
                else:
                    self.result.value = self.format_number(
                        1 / float(self.result.value)
                    )
                    self.new_operand = True

            elif data in ("2√x"):
                self.result.value = self.format_number(
                    math.sqrt(float(self.result.value))
                )
                self.new_operand = True

            elif data in ("3√x"):
                self.result.value = self.format_number(
                    math.cbrt(float(self.result.value))
                )
                self.new_operand = True

            elif data in ("ln"):
                self.result.value = self.format_number(
                    math.log(float(self.result.value))
                )
                self.new_operand = True

            elif data in ("log10"):
                self.result.value = self.format_number(
                    math.log10(float(self.result.value))
                )
                self.new_operand = True

            elif data in ("x!"):
                val = float(self.result.value)
                if val < 0 or val % 1 != 0:
                    self.result.value = "Error"
                    self.reset()
                else:
                    self.result.value = self.format_number(math.factorial(int(val)))
                    self.new_operand = True

            elif data in ("sin"):
                val = float(self.result.value)
                self.result.value = self.format_number(
                    math.asin(val) if self.is_2nd else math.sin(val)
                )
                self.new_operand = True

            elif data in ("cos"):
                val = float(self.result.value)
                self.result.value = self.format_number(
                    math.acos(val) if self.is_2nd else math.cos(val)
                )
                self.new_operand = True

            elif data in ("tan"):
                val = float(self.result.value)
                self.result.value = self.format_number(
                    math.atan(val) if self.is_2nd else math.tan(val)
                )
                self.new_operand = True

            elif data in ("sinh"):
                val = float(self.result.value)
                self.result.value = self.format_number(
                    math.asinh(val) if self.is_2nd else math.sinh(val)
                )
                self.new_operand = True

            elif data in ("cosh"):
                val = float(self.result.value)
                self.result.value = self.format_number(
                    math.acosh(val) if self.is_2nd else math.cosh(val)
                )
                self.new_operand = True

            elif data in ("tanh"):
                val = float(self.result.value)
                self.result.value = self.format_number(
                    math.atanh(val) if self.is_2nd else math.tanh(val)
                )
                self.new_operand = True

        except (ValueError, ZeroDivisionError, OverflowError):
            self.result.value = "Error"
            self.reset()

        self.update()

    def format_number(self, num):
        if num % 1 == 0:
            return int(num)
        else:
            return num

    def calculate(self, operand1, operand2, operator):
        if operator == "+":
            return self.format_number(operand1 + operand2)

        elif operator == "-":
            return self.format_number(operand1 - operand2)

        elif operator == "*":
            return self.format_number(operand1 * operand2)

        elif operator == "/":
            if operand2 == 0:
                return "Error"
            else:
                return self.format_number(operand1 / operand2)

        elif operator == "x^y":
            return self.format_number(math.pow(operand1, operand2))

        elif operator == "y√x":
            if operand2 == 0:
                return "Error"
            else:
                return self.format_number(math.pow(operand1, 1 / operand2))

        elif operator == "EE":
            return self.format_number(operand1 * math.pow(10, operand2))

    def reset(self):
        self.operator = "+"
        self.operand1 = 0
        self.new_operand = True


def main(page: ft.Page):
    page.title = "Appleの電卓のパクリ"
    # create application instance
    calc = CalculatorApp()

    # add application's root control to the page
    page.add(calc)


if __name__ == "__main__":
    ft.run(main)