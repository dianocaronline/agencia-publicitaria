from calendar import monthrange
from datetime import date

def advance_due(day, months):
    year, month = divmod(day.year*12+day.month-1+months,12)
    month += 1
    return date(year,month,min(day.day,monthrange(year,month)[1]))
