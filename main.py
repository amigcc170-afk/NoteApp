
import os
from datetime import date

from kivy.app import App
from kivy.core.text import DEFAULT_FONT, LabelBase
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.properties import ListProperty, NumericProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen
from kivy.uix.textinput import TextInput
from kivy.utils import escape_markup, platform

from database import Database

# ------------------------------------------------------------------
# Persian support
# ------------------------------------------------------------------
try:
    import arabic_reshaper
    try:
        from bidi import get_display            # python-bidi >= 0.5
    except ImportError:
        from bidi.algorithm import get_display  # older python-bidi
    HAS_PERSIAN_LIBS = True
except ImportError:
    HAS_PERSIAN_LIBS = False
    print("WARNING: run  pip install arabic-reshaper python-bidi  "
          "for correct Persian text.")


def fa(text):
    """Make a (Persian) string displayable in Kivy:
    reshape = connect the letters, get_display = right-to-left order."""
    text = str(text)
    if not HAS_PERSIAN_LIBS:
        return text
    return "\n".join(get_display(arabic_reshaper.reshape(line))
                     for line in text.split("\n"))


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_CANDIDATES = [

    (os.path.join(BASE_DIR, "fonts", "Vazirmatn-Regular.ttf"),
     os.path.join(BASE_DIR, "fonts", "Vazirmatn-Bold.ttf")),
    ("C:/Windows/Fonts/tahoma.ttf", "C:/Windows/Fonts/tahomabd.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    
    ("/system/fonts/NotoNaskhArabic-Regular.ttf",
     "/system/fonts/NotoNaskhArabic-Bold.ttf"),
    ("/system/fonts/DroidSansArabic.ttf", "/system/fonts/DroidSansArabic.ttf"),
]


def setup_font():
    """Replace Kivy's default font (Roboto has no Persian letters)."""
    for regular, bold in FONT_CANDIDATES:
        if os.path.exists(regular):
            LabelBase.register(
                DEFAULT_FONT,
                fn_regular=regular,
                fn_bold=bold if os.path.exists(bold) else regular)
            return regular
    print("WARNING: no Persian-capable font found.")
    return None


setup_font()

if platform == "android":

    Window.softinput_mode = "below_target"


GREEN = (0.2, 0.7, 0.3, 1)
RED = (0.85, 0.2, 0.2, 1)
#Ghesmat Mah Hay Saal Baray Sabt Tarikh

MONTH_NAMES = ["ژانویه", "فوریه", "مارس", "آوریل", "مه", "ژوئن",
               "ژوئیه", "اوت", "سپتامبر", "اکتبر", "نوامبر", "دسامبر"]

# Shomare Hay Farsi Va English
DIGIT_MAP = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫",
                          "01234567890123456789.")


def shift_month(month, delta):
    """'2026-11' + 1 -> '2026-12', '2026-12' + 1 -> '2027-01'."""
    year, mon = map(int, month.split("-"))
    index = year * 12 + (mon - 1) + delta
    return f"{index // 12}-{index % 12 + 1:02d}"


def month_label(month):
    """'2026-11' -> 'نوامبر 2026'."""
    year, mon = map(int, month.split("-"))
    return f"{MONTH_NAMES[mon - 1]} {year}"


def parse_amount(text):
    
    try:
        value = float(text.translate(DIGIT_MAP).strip())
    except ValueError:
        return None
    return value if value > 0 else None


def show_message(text):
    """Small popup used for validation errors."""
    Popup(title=fa("توجه"),
          content=Label(text=fa(text), halign="center"),
          size_hint=(0.8, 0.3)).open()

#Ghesmat Taiid Delete Category
def ask_confirm(text, on_yes):
    """Yes/No popup. on_yes() is called only if the user presses Yes."""
    box = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(10))
    box.add_widget(Label(text=fa(text), halign="center"))
    buttons = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
    popup = Popup(title=fa("تایید"), content=box, size_hint=(0.85, 0.4))

    no_btn = Button(text=fa("خیر"))
    yes_btn = Button(text=fa("بله، حذف کن"))
    no_btn.bind(on_release=popup.dismiss)

    def confirmed(*_):
        popup.dismiss()
        on_yes()

    yes_btn.bind(on_release=confirmed)
    buttons.add_widget(no_btn)
    buttons.add_widget(yes_btn)
    box.add_widget(buttons)
    popup.open()


# ------------------------------------------------------------------
# Category Custom
# ------------------------------------------------------------------
class AmountInput(TextInput):

    def insert_text(self, substring, from_undo=False):
        substring = substring.translate(DIGIT_MAP)
        return super().insert_text(substring, from_undo=from_undo)


class FaTextInput(TextInput):

    raw = StringProperty("")

    def insert_text(self, substring, from_undo=False):
        self.raw += substring.replace("\n", " ")
        self._show_raw()

    def do_backspace(self, from_undo=False, mode="bkspc"):
        self.raw = self.raw[:-1]
        self._show_raw()

    def _show_raw(self):
        self.text = fa(self.raw)

    def clear_input(self):
        self.raw = ""
        self.text = ""


# ------------------------------------------------------------------
# Screens
# ------------------------------------------------------------------
class DashboardScreen(Screen):
    """Main screen: choose month, set income, see the summary."""
    month_text = StringProperty("")
    income_text = StringProperty("")
    spent_text = StringProperty("")
    remaining_text = StringProperty("")
    remaining_color = ListProperty(GREEN)
    category_text = StringProperty("")
    progress = NumericProperty(0)

    def on_kv_post(self, base_widget):

        self.refresh()

    def on_pre_enter(self):

        if "income_input" in self.ids:
            self.refresh()

    def refresh(self):
        app = App.get_running_app()
        month = app.current_month
        income = app.db.get_income(month)
        spent = app.db.total_expenses(month)
        remaining = income - spent

        self.month_text = fa(month_label(month))
        self.income_text = fa(f"درآمد: {income:,.2f}")
        self.spent_text = fa(f"خرج کردی: {spent:,.2f}")
        self.remaining_text = fa(f"باقی مانده: {remaining:,.2f}")
        self.remaining_color = GREEN if remaining >= 0 else RED
        self.progress = min(spent / income * 100, 100) if income > 0 else 0
        self.ids.income_input.text = f"{income:g}" if income else ""

        totals = app.db.totals_by_category(month)
        if totals:
            lines = [fa("برای چه چیزهایی خرج کردی:")]
            lines += [fa(f"{name}: {total:,.2f}") for name, total in totals]
            self.category_text = "\n".join(lines)
        else:
            self.category_text = fa("این ماه هنوز خرجی ثبت نکردی.")

    def change_month(self, delta):
        app = App.get_running_app()
        app.current_month = shift_month(app.current_month, delta)
        self.refresh()

    def save_income(self, text):
        amount = parse_amount(text)
        if amount is None:
            show_message("لطفا یک درآمد معتبر وارد کن\n(عددی بزرگتر از صفر).")
            return
        app = App.get_running_app()
        app.db.set_income(app.current_month, amount)
        self.refresh()


class AddExpenseScreen(Screen):

    categories = ListProperty([])
    shaped_to_name = {}

    def on_pre_enter(self):
        self.load_categories()

    def load_categories(self, select=None):
        if "category_spinner" not in self.ids:
            return
        app = App.get_running_app()
        names = app.db.get_categories()
        self.shaped_to_name = {fa(n): n for n in names}
        self.categories = list(self.shaped_to_name.keys())

        spinner = self.ids.category_spinner
        wanted = fa(select) if select else spinner.text
        if wanted in self.shaped_to_name:
            spinner.text = wanted
        elif self.categories:
            spinner.text = self.categories[0]
        else:
            spinner.text = ""

    def add_category(self, name):
        name = name.strip()
        if not name:
            show_message("اسم دسته رو بنویس.")
            return
        app = App.get_running_app()
        if not app.db.add_category(name):
            show_message("این دسته قبلا وجود داره.")
            return
        self.ids.new_category_input.clear_input()
        self.load_categories(select=name)

    def delete_category(self, category_shaped):
        name = self.shaped_to_name.get(category_shaped)
        if name is None:
            show_message("اول یک دسته انتخاب کن.")
            return
        ask_confirm(
            f'دسته "{name}" حذف بشه؟\n(خرج های قبلی این دسته سر جاشون می مونن)',
            lambda: self._do_delete_category(name))

    def _do_delete_category(self, name):
        App.get_running_app().db.delete_category(name)
        self.load_categories()

    def save_expense(self, title, amount_text, category_shaped):
        title = title.strip()
        amount = parse_amount(amount_text)
        category = self.shaped_to_name.get(category_shaped)
        if not title:
            show_message("بنویس برای چی خرج کردی.")
            return
        if amount is None:
            show_message("لطفا یک مبلغ معتبر وارد کن\n(عددی بزرگتر از صفر).")
            return
        if category is None:
            show_message("یک دسته انتخاب کن.")
            return

        app = App.get_running_app()
        app.db.add_expense(app.current_month, title, amount, category)


        self.ids.title_input.clear_input()
        self.ids.amount_input.text = ""
        self.manager.current = "dashboard"


class HistoryScreen(Screen):
    title_text = StringProperty("")

    def on_pre_enter(self):
        if "list_box" in self.ids:
            self.refresh()

    def refresh(self):
        app = App.get_running_app()
        self.title_text = fa(f"خرج های {month_label(app.current_month)}")

        box = self.ids.list_box
        box.clear_widgets()
        expenses = app.db.get_expenses(app.current_month)

        if not expenses:
            box.add_widget(Label(text=fa("هنوز خرجی ثبت نشده."),
                                 size_hint_y=None, height=dp(60)))
            return

        for e in expenses:
            row = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(6))

            delete = Button(text=fa("حذف"), size_hint_x=None, width=dp(70))
            delete.bind(on_release=lambda _btn, eid=e["id"]: self.delete(eid))

            amount = Label(text=f"{e['amount']:,.2f}", size_hint_x=0.35)

            info = Label(
                text=(f"{escape_markup(fa(e['title']))}\n"
                      f"[size=12sp]"
                      f"{escape_markup(fa(e['category'] + ' | ' + e['created']))}"
                      f"[/size]"),
                markup=True, halign="right", valign="middle")
            info.bind(size=lambda w, _: setattr(w, "text_size", w.size))

            row.add_widget(delete)
            row.add_widget(amount)
            row.add_widget(info)
            box.add_widget(row)

    def delete(self, expense_id):
        App.get_running_app().db.delete_expense(expense_id)
        self.refresh()


# ------------------------------------------------------------------
# App
# ------------------------------------------------------------------
class ExpenseApp(App):
    title = "Expense Manager"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.db = Database(os.path.join(self.user_data_dir, "expenses.db"))
        self.current_month = date.today().strftime("%Y-%m")

    def on_start(self):
        Window.bind(on_keyboard=self.on_back_key)

    def on_back_key(self, window, key, *args):
        if key == 27 and self.root.current != "dashboard":
            self.root.current = "dashboard"
            return True   # we handled it, don't close the app
        return False

    def fa(self, text):
        return fa(text)


if __name__ == "__main__":
    if platform != "android":
        Window.size = (400, 700)  # phone-like window when testing on desktop
    ExpenseApp().run()
