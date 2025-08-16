import pandas as pd
import numpy as np
from datetime import datetime

# Читаем CSV файл
df = pd.read_csv('Планы сдэк.csv')

# Преобразуем столбец даты
df['дата'] = pd.to_datetime(df['дата'])

# Очищаем столбец выручки - заменяем строковые значения на NaN
df['Выручка (услуги)'] = pd.to_numeric(df['Выручка (услуги)'], errors='coerce')

# Удаляем строки с пустыми значениями выручки
df = df.dropna(subset=['Выручка (услуги)'])

# Извлекаем месяц и год
df['месяц'] = df['дата'].dt.month
df['год'] = df['дата'].dt.year

# Группируем по месяцу и году, считаем среднюю выручку
monthly_revenue = df.groupby(['год', 'месяц'])['Выручка (услуги)'].mean().reset_index()

# Создаем сводную таблицу по месяцам (среднее по всем годам)
monthly_avg = monthly_revenue.groupby('месяц')['Выручка (услуги)'].mean().reset_index()

# Рассчитываем сезонность (отношение к предыдущему месяцу)
seasonality = []
for i, row in monthly_avg.iterrows():
    current_month = row['месяц']
    current_revenue = row['Выручка (услуги)']
    
    if current_month == 1:  # Январь - сравниваем с декабрем
        prev_month = 12
    else:
        prev_month = current_month - 1
    
    prev_revenue = monthly_avg[monthly_avg['месяц'] == prev_month]['Выручка (услуги)'].iloc[0]
    
    if prev_revenue > 0:
        seasonality_pct = (current_revenue / prev_revenue - 1) * 100
    else:
        seasonality_pct = 0
    
    seasonality.append(seasonality_pct)

monthly_avg['Сезонность (%)'] = seasonality

# Создаем названия месяцев
month_names = {
    1: 'Январь', 2: 'Февраль', 3: 'Март', 4: 'Апрель', 5: 'Май', 6: 'Июнь',
    7: 'Июль', 8: 'Август', 9: 'Сентябрь', 10: 'Октябрь', 11: 'Ноябрь', 12: 'Декабрь'
}

monthly_avg['Месяц'] = monthly_avg['месяц'].map(month_names)

# Сортируем по месяцам
monthly_avg = monthly_avg.sort_values('месяц')

# Рассчитываем общую среднюю сезонность
avg_seasonality = monthly_avg['Сезонность (%)'].mean()

print("=" * 80)
print("АНАЛИЗ СЕЗОННОСТИ ВЫРУЧКИ СДЭК")
print("=" * 80)
print("Сезонность рассчитывается как изменение относительно предыдущего месяца")
print("(январь сравнивается с декабрем предыдущего года)")
print("=" * 80)

# Выводим таблицу
print(f"{'Месяц':<12} {'Средняя выручка':<15} {'Сезонность (%)':<15}")
print("-" * 50)

for _, row in monthly_avg.iterrows():
    month = row['Месяц']
    revenue = row['Выручка (услуги)']
    seasonality = row['Сезонность (%)']
    
    print(f"{month:<12} {revenue:<15.0f} {seasonality:<15.1f}")

print("-" * 50)
print(f"{'ОБЩАЯ СРЕДНЯЯ':<12} {'':<15} {avg_seasonality:<15.1f}")
print("=" * 80)

# Дополнительная статистика
print("\nДОПОЛНИТЕЛЬНАЯ СТАТИСТИКА:")
print(f"Максимальная сезонность: {monthly_avg['Сезонность (%)'].max():.1f}%")
print(f"Минимальная сезонность: {monthly_avg['Сезонность (%)'].min():.1f}%")
print(f"Стандартное отклонение: {monthly_avg['Сезонность (%)'].std():.1f}%")

# Находим месяцы с максимальной и минимальной сезонностью
max_month = monthly_avg.loc[monthly_avg['Сезонность (%)'].idxmax(), 'Месяц']
min_month = monthly_avg.loc[monthly_avg['Сезонность (%)'].idxmin(), 'Месяц']

print(f"Месяц с максимальным ростом: {max_month}")
print(f"Месяц с максимальным падением: {min_month}")

# Сохраняем результаты в файл
with open('результаты_анализа.txt', 'w', encoding='utf-8') as f:
    f.write("=" * 80 + "\n")
    f.write("АНАЛИЗ СЕЗОННОСТИ ВЫРУЧКИ СДЭК\n")
    f.write("=" * 80 + "\n")
    f.write("Сезонность рассчитывается как изменение относительно предыдущего месяца\n")
    f.write("(январь сравнивается с декабрем предыдущего года)\n")
    f.write("=" * 80 + "\n\n")
    
    f.write(f"{'Месяц':<12} {'Средняя выручка':<15} {'Сезонность (%)':<15}\n")
    f.write("-" * 50 + "\n")
    
    for _, row in monthly_avg.iterrows():
        month = row['Месяц']
        revenue = row['Выручка (услуги)']
        seasonality = row['Сезонность (%)']
        f.write(f"{month:<12} {revenue:<15.0f} {seasonality:<15.1f}\n")
    
    f.write("-" * 50 + "\n")
    f.write(f"{'ОБЩАЯ СРЕДНЯЯ':<12} {'':<15} {avg_seasonality:<15.1f}\n")
    f.write("=" * 80 + "\n")

print(f"\nРезультаты сохранены в файл 'результаты_анализа.txt'")
