import requests
import os
from terminaltables import AsciiTable
from datetime import datetime, timedelta
import time
from dotenv import load_dotenv

HH_MOSCOW_AREA_ID = 1
HH_RESULTS_PER_PAGE = 100

SJ_MOSCOW_TOWN_ID = 4
SJ_IT_CATALOGUE_ID = 48
SJ_RESULTS_PER_PAGE = 100

def predict_salary(salary_from, salary_to):
    if salary_from and salary_to:
        return int((salary_from + salary_to) / 2)
    elif salary_from:
        return int(salary_from * 1.2)
    elif salary_to:
        return int(salary_to * 0.8)
    return None


def predict_rub_salary_hh(vacancy):
    salary = vacancy.get('salary')
    if salary and salary.get('currency') == 'RUR':
        return predict_salary(salary.get('from'), salary.get('to'))
    return None


def predict_rub_salary_sj(vacancy):
    if vacancy.get('currency') == 'rub':
        payment_from = vacancy.get('payment_from')
        payment_to = vacancy.get('payment_to')
        if payment_from or payment_to:
            return predict_salary(payment_from, payment_to)
    return None


def get_vacancies_from_hh(language):
    url = 'https://api.hh.ru/vacancies'
    page = 0
    vacancies = []
    total_found = 0

    while True:
        days_interval = timedelta(days=30)
        date_from = (datetime.now() - days_interval).strftime('%Y-%m-%d')

        params = {
            'area': HH_MOSCOW_AREA_ID,
            'text': f'программист {language}',
            'page': page,
            'per_page': HH_RESULTS_PER_PAGE,
            'date_from': date_from
        }

        response = requests.get(url, params=params)
        response.raise_for_status()
        hh_response_data = response.json()

        if page == 0:
            total_found = hh_response_data['found']

        vacancies.extend(hh_response_data.get('items', []))

        if page >= hh_response_data.get('pages', 0) - 1:
            break

        page += 1
        time.sleep(0.1)

    return vacancies, total_found


def get_hh_statistic(vacancies, total_found):
    salaries = [predict_rub_salary_hh(v) for v in vacancies]
    valid_salaries = [s for s in salaries if s]

    if not valid_salaries:
        return {
            'vacancies_found': total_found,
            'vacancies_processed': 0,
            'average_salary': 0
        }

    average_salary = int(sum(valid_salaries) / len(valid_salaries))

    return {
        'vacancies_found': total_found,
        'vacancies_processed': len(valid_salaries),
        'average_salary': average_salary
    }


def make_all_language_stat_from_hh(languages):
    stat = {}
    for language in languages:
        vacancies, total_found = get_vacancies_from_hh(language)
        stat[language.lower()] = get_hh_statistic(vacancies, total_found)
    return stat


def get_vacancies_from_sj(language):
    api_key = os.getenv("SECRET_KEY")
    if not api_key:
        raise ValueError("SECRET_KEY not found in environment variables")

    url = 'https://api.superjob.ru/2.0/vacancies/'
    page = 0
    vacancies = []
    total_found = 0

    headers = {'X-Api-App-Id': api_key}

    while True:
        params = {
            'town': SJ_MOSCOW_TOWN_ID,
            'catalogues': SJ_IT_CATALOGUE_ID,
            'keyword': f'программист {language}',
            'count': SJ_RESULTS_PER_PAGE,
            'page': page
        }

        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        sj_response_data = response.json()

        if page == 0:
            total_found = sj_response_data.get('total', 0)

        vacancies.extend(sj_response_data.get('objects', []))

        if not sj_response_data.get('more', False):
            break

        page += 1
        time.sleep(0.1)

    return vacancies, total_found


def get_sj_statistic(vacancies, total_found):
    salaries = [predict_rub_salary_sj(v) for v in vacancies]
    valid_salaries = [s for s in salaries if s]

    if not valid_salaries:
        return {
            'vacancies_found': total_found,
            'vacancies_processed': 0,
            'average_salary': 0
        }

    average_salary = int(sum(valid_salaries) / len(valid_salaries))

    return {
        'vacancies_found': total_found,
        'vacancies_processed': len(valid_salaries),
        'average_salary': average_salary
    }


def make_all_language_stat_from_sj(languages):
    stat = {}
    for language in languages:
        try:
            vacancies, total_found = get_vacancies_from_sj(language)
            stat[language.lower()] = get_sj_statistic(vacancies, total_found)
        except (requests.RequestException, ValueError):
            stat[language.lower()] = {
                'vacancies_found': 0,
                'vacancies_processed': 0,
                'average_salary': 0
            }
    return stat


def make_table(site_name, statistic):
    title = f"{site_name} Moscow"
    table_data = [["Язык программирования", "Найдено вакансий",
                   "Обработано вакансий", "Средняя зарплата"]]

    for language, stats in statistic.items():
        table_data.append([
            language,
            stats["vacancies_found"],
            stats["vacancies_processed"],
            stats["average_salary"]
        ])

    table = AsciiTable(table_data, title)
    return table.table


def main():
    load_dotenv()

    languages = ['Python', 'C', 'C#', 'C++', 'Java', 'JS', 'Ruby', 'Go', '1с']

    print(make_table("HeadHunter", make_all_language_stat_from_hh(languages)))
    print(make_table("SuperJob", make_all_language_stat_from_sj(languages)))


if __name__ == '__main__':
    main()
