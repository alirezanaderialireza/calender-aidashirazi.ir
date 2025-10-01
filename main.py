import sqlite3
import datetime
import jdatetime
from dateutil.relativedelta import relativedelta
from flask import Flask, jsonify
from flask_cors import CORS

# 1. راه‌اندازی سرور و تنظیمات CORS
app = Flask(__name__)
# این خط به سرور می‌گوید که فقط به سایت شما اجازه دسترسی بدهد
CORS(app, resources={r"/api/*": {"origins": "https://aidashirazi.ir"}})

# 2. آدرس کامل فایل دیتابیس شما در سرور PythonAnywhere
DATABASE_FILE = '/home/alirezaanaderi/calendar.db'


# 3. توابع کمکی (بدون تغییر)
def adjust_for_weekend(event_date):
    if event_date.weekday() == 4:  # Friday
        return event_date + datetime.timedelta(days=1)
    return event_date


def calculate_event_dates(rules, year):
    final_events = []
    gregorian_year_start = jdatetime.date(year, 1, 1).togregorian()
    gregorian_year_end = jdatetime.date(year, 12, 29, locale='fa_IR').togregorian()

    for rule in rules:
        if rule['rule_type'] == 'DAYS_AFTER_QUARTER_END':
            shamsi_quarters = [3, 6, 9, 12]
            for month in shamsi_quarters:
                day = 31 if 1 <= month <= 6 else 30
                if month == 12: day = 29  # ساده‌سازی برای سال غیرکبیسه

                end_of_quarter_shamsi = jdatetime.date(year, month, day, locale='fa_IR')
                quarter_end_gregorian = end_of_quarter_shamsi.togregorian()
                event_date = quarter_end_gregorian + datetime.timedelta(days=int(rule['rule_value']))
                adjusted_date = adjust_for_weekend(event_date)
                shamsi_date = jdatetime.date.fromgregorian(date=adjusted_date)
                final_events.append({
                                        'title': f"{rule['event_name']} - فصل {jdatetime.date(year, month, 1, locale='fa_IR').strftime('%B')}",
                                        'date': shamsi_date.strftime('%Y-%m-%d')})

        elif rule['rule_type'] == 'END_OF_MONTH':
            current_date = gregorian_year_start
            while current_date <= gregorian_year_end:
                end_of_next_month = datetime.date(current_date.year, current_date.month, 1) + relativedelta(months=2,
                                                                                                            days=-1)
                adjusted_date = adjust_for_weekend(end_of_next_month)
                shamsi_date = jdatetime.date.fromgregorian(date=adjusted_date)
                shamsi_month_name = jdatetime.date.fromgregorian(date=current_date, locale='fa_IR').strftime('%B')
                final_events.append({'title': f"{rule['event_name']} (مربوط به {shamsi_month_name})",
                                     'date': shamsi_date.strftime('%Y-%m-%d')})
                current_date += relativedelta(months=1)

        elif rule['rule_type'] == 'DAYS_AFTER_YEAR_END':
            year_end_gregorian = jdatetime.date(year, 12, 29, locale='fa_IR').togregorian()
            event_date = year_end_gregorian + datetime.timedelta(days=int(rule['rule_value']))
            adjusted_date = adjust_for_weekend(event_date)
            shamsi_date = jdatetime.date.fromgregorian(date=adjusted_date)
            final_events.append({'title': rule['event_name'], 'date': shamsi_date.strftime('%Y-%m-%d')})

        elif rule['rule_type'] == 'FIXED_SHAMSI_DATE':
            month, day = map(int, rule['rule_value'].split('-'))
            event_jdate = jdatetime.date(year, month, day, locale='fa_IR')
            event_gdate = event_jdate.togregorian()
            adjusted_date = adjust_for_weekend(event_gdate)
            shamsi_date = jdatetime.date.fromgregorian(date=adjusted_date)
            final_events.append({'title': rule['event_name'], 'date': shamsi_date.strftime('%Y-%m-%d')})

    final_events.sort(key=lambda x: x['date'])
    return final_events


# 4. تعریف مسیر API با استفاده از SQLite
@app.route("/api/events/<int:year>", methods=['GET'])
def get_calendar_events(year):
    connection = None
    try:
        # اتصال به فایل SQLite
        connection = sqlite3.connect(DATABASE_FILE)
        connection.row_factory = sqlite3.Row  # این خط مهم برای دسترسی به ستون‌ها با نام است

        cursor = connection.cursor()
        cursor.execute("SELECT * FROM EventRules")
        # تبدیل ردیف‌ها به دیکشنری برای سازگاری با کد قبلی
        rules = [dict(row) for row in cursor.fetchall()]

        calculated_events = calculate_event_dates(rules, year)
        return jsonify(calculated_events)
    except Exception as e:
        print(f"Error occurred: {e}")
        return jsonify({"error": "An internal server error occurred.", "details": str(e)}), 500
    finally:
        if connection:
            connection.close()


# این بخش برای اجرا روی کامپیوتر شخصی است و روی PythonAnywhere استفاده نمی‌شود
if __name__ == '__main__':
    app.run(debug=True)