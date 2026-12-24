#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DNS speed tester — Valid list from public-dns.info, home country separated, multilingual UI."""
import concurrent.futures
import ipaddress
import json
import os
import random
import socket
import struct
import subprocess
import sys
import threading
import time
import tkinter as tk
import urllib.request
from tkinter import messagebox, ttk

__version__ = "1.2.1"
APP_DIR = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
LIST_PATH = os.path.join(APP_DIR, "dns_list.json")
PENDING_PATH = os.path.join(APP_DIR, "pending_apply.json")
VALID_URL = "https://public-dns.info/nameservers.json"  # Download valid nameservers: JSON

KNOWN_COUNTRY = {
    "8.8.8.8": "US", "9.9.9.9": "CH", "208.67.222.222": "US",
    "94.140.14.14": "CY", "77.88.8.8": "RU", "185.228.168.9": "US",
    "8.26.56.26": "US", "4.2.2.4": "US", "199.85.126.10": "US",
}

COUNTRY_NAMES = {
    "IR": "Iran", "AF": "Afghanistan", "IQ": "Iraq", "TR": "Türkiye", "PK": "Pakistan",
    "AE": "UAE", "SA": "Saudi Arabia", "QA": "Qatar", "KW": "Kuwait", "OM": "Oman",
    "BH": "Bahrain", "AZ": "Azerbaijan", "AM": "Armenia", "GE": "Georgia", "TM": "Turkmenistan",
    "UZ": "Uzbekistan", "TJ": "Tajikistan", "KG": "Kyrgyzstan", "KZ": "Kazakhstan", "RU": "Russia",
    "CN": "China", "IN": "India", "US": "USA", "GB": "UK", "DE": "Germany", "FR": "France",
    "NL": "Netherlands", "CH": "Switzerland", "CY": "Cyprus", "ES": "Spain", "IT": "Italy",
    "SE": "Sweden", "NO": "Norway", "FI": "Finland", "DK": "Denmark", "PL": "Poland",
    "UA": "Ukraine", "JP": "Japan", "KR": "South Korea", "SG": "Singapore", "HK": "Hong Kong",
    "TW": "Taiwan", "AU": "Australia", "CA": "Canada", "BR": "Brazil", "MX": "Mexico",
    "ZA": "South Africa", "EG": "Egypt", "NG": "Nigeria", "KE": "Kenya", "ID": "Indonesia",
    "MY": "Malaysia", "TH": "Thailand", "VN": "Vietnam", "PH": "Philippines", "BD": "Bangladesh",
    "LK": "Sri Lanka", "NP": "Nepal", "SY": "Syria", "LB": "Lebanon", "JO": "Jordan",
    "IL": "Israel", "YE": "Yemen", "LY": "Libya", "TN": "Tunisia", "DZ": "Algeria",
    "MA": "Morocco", "ET": "Ethiopia", "AR": "Argentina", "CL": "Chile", "CO": "Colombia",
    "PE": "Peru", "PT": "Portugal", "GR": "Greece", "CZ": "Czechia", "HU": "Hungary",
    "RO": "Romania", "BG": "Bulgaria", "HR": "Croatia", "RS": "Serbia", "IE": "Ireland",
    "BE": "Belgium", "AT": "Austria", "NZ": "New Zealand", "CA": "Canada",
}

LANGUAGES = {"fa": "فارسی", "en": "English", "ar": "العربية", "es": "Español", "fr": "Français",
             "de": "Deutsch", "ru": "Русский", "zh": "中文", "tr": "Türkçe", "hi": "हिन्दी"}

TEXT = {
    "en": dict(title="DNS Speed Tester", tab_test="Test", tab_register="Register", test="Test",
               fastest="Fastest ↑", slowest="Slowest ↓", connect="Connect", disconnect="Disconnect",
               world="Valid world DNS", home="My country DNS", country="Country:", all="All countries",
               flag="Flag", name="Name", time="Time", unreachable="Unreachable", not_connected="● Not connected",
               selected="● Selected: {flag} {name} {ip} — press Connect", choose_first="Select a DNS from the list first.",
               windows_only="● Connecting works only on Windows", admin_title="Admin access",
               admin_msg="Setting DNS needs admin access.\nRestart as admin and connect to this DNS?",
               admin_denied="● Admin access was not granted; DNS unchanged",
               connected="● Connected to {flag} {name} {ip}", connect_failed="● Connection failed: {error}",
               restored="● Disconnected; DNS restored to previous setting",
               restore_failed="● Restoring previous DNS failed: {error}",
               close_title="Restore DNS", close_msg="DNS was not restored:\n{error}\nClose anyway?",
               enter_url="Enter the site address (URL).", testing="● Testing {count} DNS for {host} …",
               progress="● Testing: {done} of {total}", site_ip="Site IP {host}: {ip}",
               no_answer="Site IP {host}: no DNS answered", test_done="● Test done: {good} of {total} DNS answered",
               name_label="DNS name:", ip_label="DNS IP:", country_code="Country code (optional, e.g. IR or US):",
               register="Register", update="Update DNS list",
               manual_list='My manually added DNS', edit='Edit', delete='Delete', cancel_edit='Cancel edit', save_changes='Save changes', choose_manual='● First select one of your manually added DNS', delete_title='Delete DNS', delete_msg='Delete {name} ({ip}) from your manual list?', edited_saved='✓ Changes saved: {flag} {name} — {ip}', deleted_saved='✓ Deleted: {name} — {ip}', duplicate_ip='⚠ This IP is already in your manual list',
               note="Source: Valid list from public-dns.info. Your country is separated on the right; the rest is on the left.",
               both_required="⚠ Both name and IP fields are required", invalid_ip="⚠ The IP is not valid",
               added_saved="✓ {flag} {name} {ip} added and saved", fetching="● Fetching Valid list from public-dns.info …",
               no_access="● Cannot reach the source: {error}",
               up_to_date="● List is up to date: {total} valid DNS ({home} from your country separated)",
               added_count="● {added} new DNS added; {total} valid total ({home} from your country separated)",
               fetched="● {total} valid DNS fetched; {home} from your country separated on the right",
               language="Language:", home_country="My country:", home_count="{count} DNS from my country",
               of_count="{shown} of {total} DNS", home_selected="● Home country: {flag} {code}"),
    "fa": dict(title="تست سرعت DNS", tab_test="تست", tab_register="ثبت", test="تست",
               fastest="سریع‌ترین ↑", slowest="کندترین ↓", connect="اتصال", disconnect="قطع اتصال",
               world="DNSهای معتبر جهان (Valid)", home="DNSهای کشور من", country="کشور:", all="همه کشورها",
               flag="پرچم", name="نام", time="زمان", unreachable="خارج از دسترس", not_connected="● متصل نیست",
               selected="● انتخاب شد: {flag} {name} {ip} — دکمه «اتصال» را بزن",
               choose_first="اول یک DNS را از فهرست انتخاب کن.", windows_only="● اتصال فقط روی ویندوز کار می‌کند",
               admin_title="دسترسی ادمین",
               admin_msg="برای ست کردن DNS دسترسی ادمین لازم است.\nبرنامه با دسترسی ادمین دوباره اجرا شود و به همین DNS وصل شود؟",
               admin_denied="● دسترسی ادمین داده نشد؛ DNS عوض نشد",
               connected="● وصل به {flag} {name} {ip}", connect_failed="● اتصال انجام نشد: {error}",
               restored="● قطع شد و DNS به حالت قبل برگشت", restore_failed="● برگشت به حالت قبل انجام نشد: {error}",
               close_title="برگشت DNS", close_msg="DNS به حالت قبل برنگشت:\n{error}\nباز هم برنامه بسته شود؟",
               enter_url="آدرس سایت (URL) را وارد کن.", testing="● در حال تست {count} DNS برای {host} …",
               progress="● تست: {done} از {total}", site_ip="IP سایت {host}: {ip}",
               no_answer="IP سایت {host}: هیچ DNSای جواب نداد",
               test_done="● تست تمام شد: {good} از {total} DNS جواب دادند",
               name_label="نام DNS:", ip_label="IP DNS:", country_code="کد کشور (اختیاری، مثل IR یا US):",
               register="ثبت", update="به‌روزرسانی فهرست DNS",
               manual_list='DNSهای دستی من', edit='ویرایش', delete='حذف', cancel_edit='لغو ویرایش', save_changes='ذخیره تغییرات', choose_manual='● اول یکی از DNSهای دستی\u200cات را انتخاب کن', delete_title='حذف DNS', delete_msg='«{name}» ({ip}) از فهرست دستی\u200cات حذف شود؟', edited_saved='✓ تغییرات ذخیره شد: {flag} {name} — {ip}', deleted_saved='✓ حذف شد: {name} — {ip}', duplicate_ip='⚠ این IP از قبل در فهرست دستی\u200cات هست',
               note="مرجع: فهرست Valid سایت public-dns.info — کشور خودت جدا در سمت راست، بقیه در سمت چپ.",
               both_required="⚠ هر دو فیلد نام و IP الزامی است", invalid_ip="⚠ IP واردشده معتبر نیست",
               added_saved="✓ {flag} {name} {ip} اضافه و ذخیره شد",
               fetching="● در حال گرفتن فهرست Valid از public-dns.info …", no_access="● دسترسی به مرجع نیست: {error}",
               up_to_date="● فهرست به‌روز است: {total} DNS معتبر ({home} تا از کشور تو جدا شد)",
               added_count="● {added} DNS تازه اضافه شد؛ مجموع {total} معتبر ({home} تا از کشور تو جدا شد)",
               fetched="● {total} DNS معتبر گرفته شد؛ {home} تا از کشور تو در سمت راست جدا شد",
               language="زبان:", home_country="کشور من:", home_count="{count} DNS از کشور من",
               of_count="{shown} از {total} DNS", home_selected="● کشور من: {flag} {code}"),
    "ar": dict(title="اختبار سرعة DNS", tab_test="اختبار", tab_register="تسجيل", test="اختبار",
               fastest="الأسرع ↑", slowest="الأبطأ ↓", connect="اتصال", disconnect="قطع الاتصال",
               world="DNS العالمية الصالحة", home="DNS بلدي", country="البلد:", all="كل البلدان",
               flag="العلم", name="الاسم", time="الوقت", unreachable="غير متاح", not_connected="● غير متصل",
               selected="● تم الاختيار: {flag} {name} {ip} — اضغط اتصال",
               choose_first="اختر DNS من القائمة أولاً.", windows_only="● الاتصال يعمل على ويندوز فقط",
               admin_title="صلاحية المسؤول",
               admin_msg="تعيين DNS يحتاج صلاحية المسؤول.\nإعادة التشغيل كمسؤول والاتصال بهذا DNS؟",
               admin_denied="● لم تُمنح صلاحية المسؤول؛ لم يتغير DNS",
               connected="● متصل بـ {flag} {name} {ip}", connect_failed="● فشل الاتصال: {error}",
               restored="● تم قطع الاتصال واستعادة DNS السابق", restore_failed="● فشلت الاستعادة: {error}",
               close_title="استعادة DNS", close_msg="لم تتم استعادة DNS:\n{error}\nإغلاق على أي حال؟",
               enter_url="أدخل عنوان الموقع (URL).", testing="● اختبار {count} DNS لـ {host} …",
               progress="● الاختبار: {done} من {total}", site_ip="IP الموقع {host}: {ip}",
               no_answer="IP الموقع {host}: لم يرد أي DNS", test_done="● انتهى الاختبار: رد {good} من {total}",
               name_label="اسم DNS:", ip_label="IP DNS:", country_code="رمز البلد (اختياري، مثل IR أو US):",
               register="تسجيل", update="تحديث قائمة DNS",
               manual_list='DNS التي أضفتها يدويًا', edit='تعديل', delete='حذف', cancel_edit='إلغاء التعديل', save_changes='حفظ التغييرات', choose_manual='● اختر أولًا أحد DNS اليدوية', delete_title='حذف DNS', delete_msg='حذف {name} ({ip}) من قائمتك اليدوية؟', edited_saved='✓ حُفظت التغييرات: {flag} {name} — {ip}', deleted_saved='✓ حُذف: {name} — {ip}', duplicate_ip='⚠ هذا IP موجود أصلًا في قائمتك اليدوية',
               note="المصدر: قائمة Valid من public-dns.info. بلدك منفصل على اليمين والباقي على اليسار.",
               both_required="⚠ حقلا الاسم وIP مطلوبان", invalid_ip="⚠ IP غير صالح",
               added_saved="✓ تمت إضافة {flag} {name} {ip} وحفظه",
               fetching="● جلب قائمة Valid من public-dns.info …", no_access="● لا يمكن الوصول إلى المصدر: {error}",
               up_to_date="● القائمة محدثة: {total} DNS صالح ({home} من بلدك منفصل)",
               added_count="● أضيف {added} DNS جديد؛ المجموع {total} ({home} من بلدك منفصل)",
               fetched="● تم جلب {total} DNS صالح؛ {home} من بلدك منفصل على اليمين",
               language="اللغة:", home_country="بلدي:", home_count="{count} DNS من بلدي",
               of_count="{shown} من {total} DNS", home_selected="● بلدي: {flag} {code}"),
    "es": dict(title="Probador de velocidad DNS", tab_test="Probar", tab_register="Registrar", test="Probar",
               fastest="Más rápido ↑", slowest="Más lento ↓", connect="Conectar", disconnect="Desconectar",
               world="DNS válidos del mundo", home="DNS de mi país", country="País:", all="Todos los países",
               flag="Bandera", name="Nombre", time="Tiempo", unreachable="Inalcanzable", not_connected="● No conectado",
               selected="● Seleccionado: {flag} {name} {ip} — pulsa Conectar",
               choose_first="Selecciona primero un DNS de la lista.", windows_only="● La conexión solo funciona en Windows",
               admin_title="Acceso de administrador",
               admin_msg="Configurar DNS necesita acceso de administrador.\n¿Reiniciar como administrador y conectar?",
               admin_denied="● No se concedió acceso de administrador; DNS sin cambios",
               connected="● Conectado a {flag} {name} {ip}", connect_failed="● Conexión fallida: {error}",
               restored="● Desconectado; DNS restaurado", restore_failed="● Restauración fallida: {error}",
               close_title="Restaurar DNS", close_msg="DNS no restaurado:\n{error}\n¿Cerrar de todos modos?",
               enter_url="Introduce la dirección del sitio (URL).", testing="● Probando {count} DNS para {host} …",
               progress="● Prueba: {done} de {total}", site_ip="IP del sitio {host}: {ip}",
               no_answer="IP del sitio {host}: ningún DNS respondió",
               test_done="● Prueba terminada: {good} de {total} DNS respondieron",
               name_label="Nombre DNS:", ip_label="IP DNS:", country_code="Código de país (opcional, ej. IR o US):",
               register="Registrar", update="Actualizar lista DNS",
               manual_list='Mis DNS añadidos manualmente', edit='Editar', delete='Eliminar', cancel_edit='Cancelar edición', save_changes='Guardar cambios', choose_manual='● Primero selecciona uno de tus DNS manuales', delete_title='Eliminar DNS', delete_msg='¿Eliminar {name} ({ip}) de tu lista manual?', edited_saved='✓ Cambios guardados: {flag} {name} — {ip}', deleted_saved='✓ Eliminado: {name} — {ip}', duplicate_ip='⚠ Esta IP ya está en tu lista manual',
               note="Fuente: lista Valid de public-dns.info. Tu país va separado a la derecha; el resto a la izquierda.",
               both_required="⚠ Nombre e IP son obligatorios", invalid_ip="⚠ La IP no es válida",
               added_saved="✓ {flag} {name} {ip} añadido y guardado",
               fetching="● Obteniendo lista Valid de public-dns.info …", no_access="● Sin acceso a la fuente: {error}",
               up_to_date="● Lista actualizada: {total} DNS válidos ({home} de tu país separados)",
               added_count="● {added} DNS nuevos; total {total} ({home} de tu país separados)",
               fetched="● {total} DNS válidos obtenidos; {home} de tu país separados a la derecha",
               language="Idioma:", home_country="Mi país:", home_count="{count} DNS de mi país",
               of_count="{shown} de {total} DNS", home_selected="● Mi país: {flag} {code}"),
    "fr": dict(title="Test de vitesse DNS", tab_test="Tester", tab_register="Enregistrer", test="Tester",
               fastest="Plus rapide ↑", slowest="Plus lent ↓", connect="Connecter", disconnect="Déconnecter",
               world="DNS valides du monde", home="DNS de mon pays", country="Pays :", all="Tous les pays",
               flag="Drapeau", name="Nom", time="Temps", unreachable="Injoignable", not_connected="● Non connecté",
               selected="● Sélectionné : {flag} {name} {ip} — cliquez Connecter",
               choose_first="Sélectionnez d'abord un DNS.", windows_only="● La connexion ne fonctionne que sous Windows",
               admin_title="Accès administrateur",
               admin_msg="Configurer le DNS nécessite l'accès administrateur.\nRedémarrer en administrateur et connecter ?",
               admin_denied="● Accès administrateur refusé ; DNS inchangé",
               connected="● Connecté à {flag} {name} {ip}", connect_failed="● Échec de connexion : {error}",
               restored="● Déconnecté ; DNS restauré", restore_failed="● Échec de restauration : {error}",
               close_title="Restaurer le DNS", close_msg="DNS non restauré :\n{error}\nFermer quand même ?",
               enter_url="Entrez l'adresse du site (URL).", testing="● Test de {count} DNS pour {host} …",
               progress="● Test : {done} sur {total}", site_ip="IP du site {host} : {ip}",
               no_answer="IP du site {host} : aucun DNS n'a répondu",
               test_done="● Test terminé : {good} DNS sur {total} ont répondu",
               name_label="Nom DNS :", ip_label="IP DNS :", country_code="Code pays (optionnel, ex. IR ou US) :",
               register="Enregistrer", update="Mettre à jour la liste DNS",
               manual_list='Mes DNS ajoutés manuellement', edit='Modifier', delete='Supprimer', cancel_edit='Annuler la modification', save_changes='Enregistrer', choose_manual="● Sélectionne d'abord un de tes DNS manuels", delete_title='Supprimer le DNS', delete_msg='Supprimer {name} ({ip}) de ta liste manuelle ?', edited_saved='✓ Modifications enregistrées : {flag} {name} — {ip}', deleted_saved='✓ Supprimé : {name} — {ip}', duplicate_ip='⚠ Cette IP est déjà dans ta liste manuelle',
               note="Source : liste Valid de public-dns.info. Votre pays est séparé à droite ; le reste à gauche.",
               both_required="⚠ Nom et IP sont requis", invalid_ip="⚠ IP invalide",
               added_saved="✓ {flag} {name} {ip} ajouté et enregistré",
               fetching="● Récupération de la liste Valid de public-dns.info …",
               no_access="● Source inaccessible : {error}",
               up_to_date="● Liste à jour : {total} DNS valides ({home} de votre pays séparés)",
               added_count="● {added} nouveaux DNS ; total {total} ({home} de votre pays séparés)",
               fetched="● {total} DNS valides récupérés ; {home} de votre pays séparés à droite",
               language="Langue :", home_country="Mon pays :", home_count="{count} DNS de mon pays",
               of_count="{shown} sur {total} DNS", home_selected="● Mon pays : {flag} {code}"),
    "de": dict(title="DNS-Geschwindigkeitstest", tab_test="Testen", tab_register="Registrieren", test="Testen",
               fastest="Schnellste ↑", slowest="Langsamste ↓", connect="Verbinden", disconnect="Trennen",
               world="Gültige DNS weltweit", home="DNS meines Landes", country="Land:", all="Alle Länder",
               flag="Flagge", name="Name", time="Zeit", unreachable="Nicht erreichbar", not_connected="● Nicht verbunden",
               selected="● Ausgewählt: {flag} {name} {ip} — Verbinden drücken",
               choose_first="Zuerst einen DNS aus der Liste wählen.",
               windows_only="● Verbinden funktioniert nur unter Windows",
               admin_title="Admin-Zugriff",
               admin_msg="DNS setzen braucht Admin-Zugriff.\nAls Admin neu starten und verbinden?",
               admin_denied="● Admin-Zugriff nicht gewährt; DNS unverändert",
               connected="● Verbunden mit {flag} {name} {ip}", connect_failed="● Verbindung fehlgeschlagen: {error}",
               restored="● Getrennt; DNS wiederhergestellt", restore_failed="● Wiederherstellung fehlgeschlagen: {error}",
               close_title="DNS wiederherstellen", close_msg="DNS nicht wiederhergestellt:\n{error}\nTrotzdem schließen?",
               enter_url="Site-Adresse (URL) eingeben.", testing="● Teste {count} DNS für {host} …",
               progress="● Test: {done} von {total}", site_ip="Site-IP {host}: {ip}",
               no_answer="Site-IP {host}: kein DNS antwortete",
               test_done="● Test fertig: {good} von {total} DNS antworteten",
               name_label="DNS-Name:", ip_label="DNS-IP:", country_code="Ländercode (optional, z. B. IR oder US):",
               register="Registrieren", update="DNS-Liste aktualisieren",
               manual_list='Meine manuell hinzugefügten DNS', edit='Bearbeiten', delete='Löschen', cancel_edit='Bearbeitung abbrechen', save_changes='Änderungen speichern', choose_manual='● Wähle zuerst einen deiner manuellen DNS', delete_title='DNS löschen', delete_msg='{name} ({ip}) aus deiner manuellen Liste löschen?', edited_saved='✓ Änderungen gespeichert: {flag} {name} — {ip}', deleted_saved='✓ Gelöscht: {name} — {ip}', duplicate_ip='⚠ Diese IP ist bereits in deiner manuellen Liste',
               note="Quelle: Valid-Liste von public-dns.info. Dein Land rechts getrennt; der Rest links.",
               both_required="⚠ Name und IP sind Pflichtfelder", invalid_ip="⚠ IP ist ungültig",
               added_saved="✓ {flag} {name} {ip} hinzugefügt und gespeichert",
               fetching="● Valid-Liste von public-dns.info wird geladen …",
               no_access="● Quelle nicht erreichbar: {error}",
               up_to_date="● Liste aktuell: {total} gültige DNS ({home} aus deinem Land getrennt)",
               added_count="● {added} neue DNS; gesamt {total} ({home} aus deinem Land getrennt)",
               fetched="● {total} gültige DNS geladen; {home} aus deinem Land rechts getrennt",
               language="Sprache:", home_country="Mein Land:", home_count="{count} DNS aus meinem Land",
               of_count="{shown} von {total} DNS", home_selected="● Mein Land: {flag} {code}"),
    "ru": dict(title="Тест скорости DNS", tab_test="Тест", tab_register="Регистрация", test="Тест",
               fastest="Быстрые ↑", slowest="Медленные ↓", connect="Подключить", disconnect="Отключить",
               world="Валидные DNS мира", home="DNS моей страны", country="Страна:", all="Все страны",
               flag="Флаг", name="Имя", time="Время", unreachable="Недоступен", not_connected="● Не подключено",
               selected="● Выбрано: {flag} {name} {ip} — нажмите Подключить",
               choose_first="Сначала выберите DNS из списка.", windows_only="● Подключение работает только в Windows",
               admin_title="Права администратора",
               admin_msg="Для установки DNS нужны права администратора.\nПерезапустить от администратора и подключиться?",
               admin_denied="● Права администратора не предоставлены; DNS не изменён",
               connected="● Подключено к {flag} {name} {ip}", connect_failed="● Ошибка подключения: {error}",
               restored="● Отключено; DNS восстановлен", restore_failed="● Ошибка восстановления: {error}",
               close_title="Восстановление DNS", close_msg="DNS не восстановлен:\n{error}\nЗакрыть всё равно?",
               enter_url="Введите адрес сайта (URL).", testing="● Тестирование {count} DNS для {host} …",
               progress="● Тест: {done} из {total}", site_ip="IP сайта {host}: {ip}",
               no_answer="IP сайта {host}: ни один DNS не ответил",
               test_done="● Тест завершён: ответили {good} из {total} DNS",
               name_label="Имя DNS:", ip_label="IP DNS:", country_code="Код страны (необязательно, напр. IR или US):",
               register="Зарегистрировать", update="Обновить список DNS",
               manual_list='Мои DNS, добавленные вручную', edit='Изменить', delete='Удалить', cancel_edit='Отменить изменение', save_changes='Сохранить изменения', choose_manual='● Сначала выберите один из ваших ручных DNS', delete_title='Удалить DNS', delete_msg='Удалить {name} ({ip}) из вашего ручного списка?', edited_saved='✓ Изменения сохранены: {flag} {name} — {ip}', deleted_saved='✓ Удалено: {name} — {ip}', duplicate_ip='⚠ Этот IP уже есть в вашем ручном списке',
               note="Источник: список Valid с public-dns.info. Ваша страна отдельно справа; остальные слева.",
               both_required="⚠ Имя и IP обязательны", invalid_ip="⚠ Неверный IP",
               added_saved="✓ {flag} {name} {ip} добавлено и сохранено",
               fetching="● Загрузка списка Valid с public-dns.info …", no_access="● Источник недоступен: {error}",
               up_to_date="● Список актуален: {total} валидных DNS ({home} из вашей страны отдельно)",
               added_count="● Добавлено {added} новых DNS; всего {total} ({home} из вашей страны отдельно)",
               fetched="● Загружено {total} валидных DNS; {home} из вашей страны отдельно справа",
               language="Язык:", home_country="Моя страна:", home_count="{count} DNS из моей страны",
               of_count="{shown} из {total} DNS", home_selected="● Моя страна: {flag} {code}"),
    "zh": dict(title="DNS 速度测试", tab_test="测试", tab_register="注册", test="测试",
               fastest="最快 ↑", slowest="最慢 ↓", connect="连接", disconnect="断开",
               world="全球有效 DNS", home="我的国家 DNS", country="国家：", all="所有国家",
               flag="国旗", name="名称", time="时间", unreachable="无法到达", not_connected="● 未连接",
               selected="● 已选择：{flag} {name} {ip} — 点击连接",
               choose_first="请先从列表中选择一个 DNS。", windows_only="● 连接仅适用于 Windows",
               admin_title="管理员权限", admin_msg="设置 DNS 需要管理员权限。\n以管理员身份重启并连接吗？",
               admin_denied="● 未授予管理员权限；DNS 未更改",
               connected="● 已连接到 {flag} {name} {ip}", connect_failed="● 连接失败：{error}",
               restored="● 已断开；DNS 已恢复", restore_failed="● 恢复失败：{error}",
               close_title="恢复 DNS", close_msg="DNS 未恢复：\n{error}\n仍要关闭吗？",
               enter_url="请输入网站地址 (URL)。", testing="● 正在为 {host} 测试 {count} 个 DNS …",
               progress="● 测试：{done} / {total}", site_ip="网站 IP {host}：{ip}",
               no_answer="网站 IP {host}：没有 DNS 响应", test_done="● 测试完成：{total} 个 DNS 中 {good} 个响应",
               name_label="DNS 名称：", ip_label="DNS IP：", country_code="国家代码（可选，如 IR 或 US）：",
               register="注册", update="更新 DNS 列表",
               manual_list='我手动添加的 DNS', edit='编辑', delete='删除', cancel_edit='取消编辑', save_changes='保存更改', choose_manual='● 请先选择一个你手动添加的 DNS', delete_title='删除 DNS', delete_msg='从你的手动列表中删除 {name}（{ip}）？', edited_saved='✓ 更改已保存：{flag} {name} — {ip}', deleted_saved='✓ 已删除：{name} — {ip}', duplicate_ip='⚠ 此 IP 已在你的手动列表中',
               note="来源：public-dns.info 的 Valid 列表。你的国家单独在右侧，其余在左侧。",
               both_required="⚠ 名称和 IP 均为必填", invalid_ip="⚠ IP 无效",
               added_saved="✓ {flag} {name} {ip} 已添加并保存",
               fetching="● 正在从 public-dns.info 获取 Valid 列表 …", no_access="● 无法访问来源：{error}",
               up_to_date="● 列表已是最新：{total} 个有效 DNS（{home} 个来自你的国家，已分开）",
               added_count="● 新增 {added} 个 DNS；共 {total} 个（{home} 个来自你的国家，已分开）",
               fetched="● 已获取 {total} 个有效 DNS；{home} 个来自你的国家，已分开在右侧",
               language="语言：", home_country="我的国家：", home_count="{count} 个来自我的国家的 DNS",
               of_count="{shown} / {total} DNS", home_selected="● 我的国家：{flag} {code}"),
    "tr": dict(title="DNS Hız Testi", tab_test="Test", tab_register="Kaydet", test="Test",
               fastest="En hızlı ↑", slowest="En yavaş ↓", connect="Bağlan", disconnect="Bağlantıyı kes",
               world="Dünyanın geçerli DNS'leri", home="Ülkemin DNS'leri", country="Ülke:", all="Tüm ülkeler",
               flag="Bayrak", name="Ad", time="Süre", unreachable="Ulaşılamıyor", not_connected="● Bağlı değil",
               selected="● Seçildi: {flag} {name} {ip} — Bağlan'a bas",
               choose_first="Önce listeden bir DNS seç.", windows_only="● Bağlantı yalnızca Windows'ta çalışır",
               admin_title="Yönetici erişimi",
               admin_msg="DNS ayarlamak yönetici erişimi ister.\nYönetici olarak yeniden başlatıp bağlanılsın mı?",
               admin_denied="● Yönetici erişimi verilmedi; DNS değişmedi",
               connected="● Bağlandı: {flag} {name} {ip}", connect_failed="● Bağlantı başarısız: {error}",
               restored="● Bağlantı kesildi; DNS geri yüklendi", restore_failed="● Geri yükleme başarısız: {error}",
               close_title="DNS geri yükleme", close_msg="DNS geri yüklenmedi:\n{error}\nYine de kapatılsın mı?",
               enter_url="Site adresini (URL) gir.", testing="● {host} için {count} DNS test ediliyor …",
               progress="● Test: {done} / {total}", site_ip="Site IP {host}: {ip}",
               no_answer="Site IP {host}: hiçbir DNS yanıt vermedi",
               test_done="● Test bitti: {total} DNS'den {good} tanesi yanıt verdi",
               name_label="DNS adı:", ip_label="DNS IP:", country_code="Ülke kodu (isteğe bağlı, örn. IR veya US):",
               register="Kaydet", update="DNS listesini güncelle",
               manual_list="Elle eklediğim DNS'ler", edit='Düzenle', delete='Sil', cancel_edit='Düzenlemeyi iptal et', save_changes='Değişiklikleri kaydet', choose_manual="● Önce elle eklediğin DNS'lerden birini seç", delete_title='DNS sil', delete_msg='{name} ({ip}) elle listenizden silinsin mi?', edited_saved='✓ Değişiklikler kaydedildi: {flag} {name} — {ip}', deleted_saved='✓ Silindi: {name} — {ip}', duplicate_ip='⚠ Bu IP zaten elle listenizde var',
               note="Kaynak: public-dns.info Valid listesi. Ülken sağda ayrı; gerisi solda.",
               both_required="⚠ Ad ve IP alanları zorunlu", invalid_ip="⚠ IP geçerli değil",
               added_saved="✓ {flag} {name} {ip} eklendi ve kaydedildi",
               fetching="● public-dns.info Valid listesi alınıyor …", no_access="● Kaynağa erişilemiyor: {error}",
               up_to_date="● Liste güncel: {total} geçerli DNS ({home} tanesi ülkenden ayrıldı)",
               added_count="● {added} yeni DNS eklendi; toplam {total} ({home} tanesi ülkenden ayrıldı)",
               fetched="● {total} geçerli DNS alındı; {home} tanesi ülkenden sağda ayrıldı",
               language="Dil:", home_country="Ülkem:", home_count="Ülkemden {count} DNS",
               of_count="{shown} / {total} DNS", home_selected="● Ülkem: {flag} {code}"),
    "hi": dict(title="DNS गति परीक्षण", tab_test="परीक्षण", tab_register="पंजीकरण", test="परीक्षण",
               fastest="सबसे तेज़ ↑", slowest="सबसे धीमा ↓", connect="कनेक्ट करें", disconnect="डिस्कनेक्ट करें",
               world="विश्व के वैध DNS", home="मेरे देश के DNS", country="देश:", all="सभी देश",
               flag="झंडा", name="नाम", time="समय", unreachable="अप्राप्य", not_connected="● कनेक्ट नहीं है",
               selected="● चुना गया: {flag} {name} {ip} — कनेक्ट दबाएँ",
               choose_first="पहले सूची से DNS चुनें।", windows_only="● कनेक्शन केवल Windows पर काम करता है",
               admin_title="एडमिन पहुँच", admin_msg="DNS सेट करने के लिए एडमिन पहुँच चाहिए।\nएडमिन के रूप में पुनः आरंभ करके कनेक्ट करें?",
               admin_denied="● एडमिन पहुँच नहीं मिली; DNS नहीं बदला",
               connected="● कनेक्ट हुआ: {flag} {name} {ip}", connect_failed="● कनेक्शन विफल: {error}",
               restored="● डिस्कनेक्ट हुआ; DNS बहाल हुआ", restore_failed="● बहाली विफल: {error}",
               close_title="DNS बहाली", close_msg="DNS बहाल नहीं हुआ:\n{error}\nफिर भी बंद करें?",
               enter_url="साइट का पता (URL) डालें।", testing="● {host} के लिए {count} DNS परीक्षण …",
               progress="● परीक्षण: {done} / {total}", site_ip="साइट IP {host}: {ip}",
               no_answer="साइट IP {host}: किसी DNS ने उत्तर नहीं दिया",
               test_done="● परीक्षण पूरा: {total} DNS में से {good} ने उत्तर दिया",
               name_label="DNS नाम:", ip_label="DNS IP:", country_code="देश कोड (वैकल्पिक, जैसे IR या US):",
               register="पंजीकरण", update="DNS सूची अपडेट करें",
               manual_list='मेरे मैन्युअल रूप से जोड़े गए DNS', edit='संपादित करें', delete='हटाएँ', cancel_edit='संपादन रद्द करें', save_changes='परिवर्तन सहेजें', choose_manual='● पहले अपने मैन्युअल DNS में से एक चुनें', delete_title='DNS हटाएँ', delete_msg='{name} ({ip}) आपकी मैन्युअल सूची से हटाएँ?', edited_saved='✓ परिवर्तन सहेजे गए: {flag} {name} — {ip}', deleted_saved='✓ हटाया गया: {name} — {ip}', duplicate_ip='⚠ यह IP पहले से आपकी मैन्युअल सूची में है',
               note="स्रोत: public-dns.info की Valid सूची। आपका देश दाईं ओर अलग है; बाकी बाईं ओर।",
               both_required="⚠ नाम और IP दोनों आवश्यक हैं", invalid_ip="⚠ IP मान्य नहीं है",
               added_saved="✓ {flag} {name} {ip} जोड़ा और सहेजा गया",
               fetching="● public-dns.info से Valid सूची लाई जा रही है …", no_access="● स्रोत तक पहुँच नहीं: {error}",
               up_to_date="● सूची अद्यतन है: {total} वैध DNS ({home} आपके देश से अलग)",
               added_count="● {added} नए DNS जुड़े; कुल {total} ({home} आपके देश से अलग)",
               fetched="● {total} वैध DNS मिले; {home} आपके देश से दाईं ओर अलग",
               language="भाषा:", home_country="मेरा देश:", home_count="मेरे देश से {count} DNS",
               of_count="{shown} / {total} DNS", home_selected="● मेरा देश: {flag} {code}"),
}


def flag(country):
    country = (country or "").strip().upper()
    if len(country) != 2 or not country.isalpha():
        return "🌐"
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in country)


def country_label(code):
    name = COUNTRY_NAMES.get(code, "")
    return f"{flag(code)} {code} {name}".strip()


def entry(name, ip, country="", reliability=None):
    return {"name": (name or "").strip().rstrip(".") or ip, "ip": ip,
            "country": (country or "").strip().upper(), "reliability": reliability}


def normalize(rows, default_country=""):
    out = []
    for row in rows or []:
        if isinstance(row, dict):
            out.append(entry(row.get("name"), row.get("ip", ""), row.get("country", default_country),
                             row.get("reliability")))
        elif isinstance(row, (list, tuple)) and len(row) >= 2:
            country = row[2] if len(row) > 2 else default_country
            out.append(entry(row[0], row[1], country or KNOWN_COUNTRY.get(row[1], "")))
    return [e for e in out if e["ip"]]


def dedup(entries):
    seen, out = set(), []
    for e in entries:
        if e["ip"] not in seen:
            seen.add(e["ip"])
            out.append(e)
    return out


def parse_valid(payload, home_country="IR"):
    """Valid list -> (home-country entries, other entries, all country codes on the site)."""
    home_country = (home_country or "IR").upper()
    home, foreign, countries = [], [], set()
    for row in payload or []:
        country = (row.get("country_id") or "").upper()
        if len(country) == 2:
            countries.add(country)
        if row.get("error"):
            continue
        ip = row.get("ip", "")
        try:
            if ipaddress.ip_address(ip).version != 4:
                continue
        except ValueError:
            continue
        e = entry(row.get("name") or row.get("as_org"), ip, country, row.get("reliability"))
        (home if country == home_country else foreign).append(e)
    return dedup(home), dedup(foreign), sorted(countries)


def load_data():
    try:
        with open(LIST_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"foreign": [], "iranian": [], "valid": [], "custom": []}


def save_data(data):
    tmp = LIST_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, LIST_PATH)


def sides_from_data(data, home_country=None):
    """Right: home-country DNS. Left: international (valid) DNS."""
    home = (home_country or data.get("home_country") or "IR").upper()
    custom = normalize(data.get("custom"))
    stored_valid = normalize(data.get("valid"))
    curated = normalize(data.get("foreign")) + normalize(data.get("iranian"), "IR")
    # The built-in curated list always stays; updates only replace the Valid part.
    pool = dedup(curated + stored_valid)
    right = dedup([e for e in pool if e["country"] == home]
                  + (normalize(data.get("iranian"), "IR") if home == "IR" else [])
                  + [e for e in custom if e["country"] == home])
    right_ips = {e["ip"] for e in right}
    left = dedup([e for e in pool if e["country"] != home]
                 + (normalize(data.get("iranian"), "IR") if home != "IR" and stored_valid else [])
                 + [e for e in custom if e["country"] != home])
    left = [e for e in left if e["ip"] not in right_ips]
    return right, left


def countries_from_data(data):
    codes = {c.upper() for c in data.get("countries", []) if len(str(c)) == 2}
    codes |= {e["country"] for e in normalize(data.get("valid")) if e["country"]}
    home = (data.get("home_country") or "IR").upper()
    codes.add(home)
    return sorted(codes)


# ---------- direct DNS query (no system cache) ----------
def build_query(host, txid):
    qname = b"".join(bytes([len(p)]) + p.encode("idna") for p in host.rstrip(".").split(".")) + b"\x00"
    return struct.pack(">HHHHHH", txid, 0x0100, 1, 0, 0, 0) + qname + struct.pack(">HH", 1, 1)


def parse_response(data, txid):
    if len(data) < 12:
        return []
    rid, _flags, qd, an, _ns, _ar = struct.unpack(">HHHHHH", data[:12])
    if rid != txid:
        return []
    pos = 12

    def skip_name(p):
        while p < len(data):
            length = data[p]
            if length == 0:
                return p + 1
            if length & 0xC0 == 0xC0:
                return p + 2
            p += length + 1
        return p

    for _ in range(qd):
        pos = skip_name(pos) + 4
    ips = []
    for _ in range(an):
        pos = skip_name(pos)
        if pos + 10 > len(data):
            break
        rtype, _rclass, _ttl, rdlen = struct.unpack(">HHIH", data[pos:pos + 10])
        pos += 10
        rdata = data[pos:pos + rdlen]
        if rtype == 1 and rdlen == 4:
            ips.append(socket.inet_ntoa(rdata))
        pos += rdlen
    return ips


def query_dns(server, host, timeout=2.0):
    txid = random.randint(0, 65535)
    start = time.time()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(timeout)
            sock.sendto(build_query(host, txid), (server, 53))
            while True:
                data, _addr = sock.recvfrom(2048)
                ips = parse_response(data, txid)
                if ips:
                    return round((time.time() - start) * 1000), ips[0]
                if time.time() - start > timeout:
                    return None, None
    except Exception:
        return None, None


# ---------- Windows apply/restore ----------
def is_admin():
    if os.name != "nt":
        return False
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def run_ps(script):
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
        capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout or "PowerShell error").strip())
    return proc.stdout.strip()


def current_interface():
    script = (
        "$c=Get-NetIPConfiguration | Where-Object {$_.IPv4DefaultGateway -ne $null} | Select-Object -First 1;"
        "if(-not $c){exit 2};"
        "$dns=@((Get-DnsClientServerAddress -InterfaceIndex $c.InterfaceIndex -AddressFamily IPv4).ServerAddresses);"
        "$guid=(Get-NetAdapter -InterfaceIndex $c.InterfaceIndex).InterfaceGuid;"
        "$ns=(Get-ItemProperty -Path \"HKLM:\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters\\Interfaces\\$guid\" "
        "-Name NameServer -ErrorAction SilentlyContinue).NameServer;"
        "[pscustomobject]@{Alias=$c.InterfaceAlias;Index=$c.InterfaceIndex;Dns=$dns;Dhcp=[string]::IsNullOrEmpty($ns)}"
        " | ConvertTo-Json -Compress")
    return json.loads(run_ps(script))


def set_dns(index, servers):
    if servers:
        joined = ",".join(f"'{s}'" for s in servers)
        run_ps(f"Set-DnsClientServerAddress -InterfaceIndex {int(index)} -ServerAddresses {joined};"
               "Clear-DnsClientCache")
    else:
        run_ps(f"Set-DnsClientServerAddress -InterfaceIndex {int(index)} -ResetServerAddresses;"
               "Clear-DnsClientCache")


class App:
    def __init__(self, root):
        self.root = root
        self.data = load_data()
        self.lang = self.data.get("language") if self.data.get("language") in TEXT else "fa"
        self.home = (self.data.get("home_country") or "IR").upper()
        self.right, self.left = sides_from_data(self.data, self.home)
        self.results = {}
        self.selected = None
        self.editing_ip = None
        self.applied = None
        self.sort_mode = None
        self.busy = False
        self.filter_code = ""

        root.geometry("1080x680")
        root.minsize(760, 480)
        self.status = tk.Label(root, anchor="e", relief="sunken", fg="red")
        self.status.pack(side="bottom", fill="x")

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True)
        self.test_tab, self.register_tab = tk.Frame(self.notebook), tk.Frame(self.notebook)
        self.notebook.add(self.test_tab, text="")
        self.notebook.add(self.register_tab, text="")

        top = tk.Frame(self.test_tab)
        top.pack(fill="x", padx=8, pady=8)
        tk.Label(top, text="URL:").pack(side="left")
        self.url = tk.Entry(top)
        self.url.pack(side="left", fill="x", expand=True, padx=6)
        self.url.bind("<Return>", lambda _e: self.start_test())
        self.test_btn = tk.Button(top, command=self.start_test)
        self.test_btn.pack(side="left")
        self.fast_btn = tk.Button(top, command=lambda: self.set_sort("asc"))
        self.fast_btn.pack(side="left", padx=4)
        self.slow_btn = tk.Button(top, command=lambda: self.set_sort("desc"))
        self.slow_btn.pack(side="left")
        self.connect_btn = tk.Button(top, command=self.connect_selected)
        self.connect_btn.pack(side="left", padx=4)
        self.disconnect_btn = tk.Button(top, command=self.disconnect)
        self.disconnect_btn.pack(side="left")

        self.result = tk.Label(self.test_tab, text="", anchor="e")
        self.result.pack(fill="x", padx=8)

        paned = ttk.PanedWindow(self.test_tab, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=8, pady=6)
        left_frame, right_frame = tk.Frame(paned), tk.Frame(paned)
        paned.add(left_frame, weight=3)
        paned.add(right_frame, weight=2)

        self.left_heading = tk.Label(left_frame, anchor="e")
        self.left_heading.pack(fill="x")
        filter_row = tk.Frame(left_frame)
        filter_row.pack(fill="x", pady=2)
        self.filter_label = tk.Label(filter_row)
        self.filter_label.pack(side="right")
        self.country_filter = ttk.Combobox(filter_row, state="readonly", width=20)
        self.country_filter.pack(side="right", padx=4)
        self.country_filter.bind("<<ComboboxSelected>>", self.on_filter)
        self.left_count = tk.Label(filter_row, text="")
        self.left_count.pack(side="left")
        self.left_tree = self.make_tree(left_frame, "left")

        self.right_heading = tk.Label(right_frame, anchor="e")
        self.right_heading.pack(fill="x")
        self.right_count = tk.Label(right_frame, text="", anchor="e")
        self.right_count.pack(fill="x", pady=2)
        self.right_tree = self.make_tree(right_frame, "right")

        # Register tab
        self.name_label = tk.Label(self.register_tab, anchor="e")
        self.name_label.pack(fill="x", padx=8, pady=(12, 2))
        self.name_entry = tk.Entry(self.register_tab, width=40, justify="right")
        self.name_entry.pack(anchor="e", padx=8)
        self.ip_label = tk.Label(self.register_tab, anchor="e")
        self.ip_label.pack(fill="x", padx=8, pady=(10, 2))
        self.ip_entry = tk.Entry(self.register_tab, width=40)
        self.ip_entry.pack(anchor="e", padx=8)
        self.country_code_label = tk.Label(self.register_tab, anchor="e")
        self.country_code_label.pack(fill="x", padx=8, pady=(10, 2))
        self.country_entry = tk.Entry(self.register_tab, width=40)
        self.country_entry.pack(anchor="e", padx=8)
        for widget in (self.name_entry, self.ip_entry, self.country_entry):
            widget.bind("<Return>", lambda _e: self.add_dns())
            widget.bind("<FocusIn>", lambda _e: self.clear_tick())
        self.register_btn = tk.Button(self.register_tab, command=self.add_dns)
        self.register_btn.pack(anchor="e", padx=8, pady=10)

        settings = tk.Frame(self.register_tab)
        settings.pack(fill="x", padx=8, pady=6)
        self.update_btn = tk.Button(settings, command=self.start_update)
        self.update_btn.pack(side="left")
        self.home_label = tk.Label(settings)
        self.home_label.pack(side="left", padx=(14, 2))
        self.home_combo = ttk.Combobox(settings, state="readonly", width=24)
        self.home_combo.pack(side="left")
        self.home_combo.bind("<<ComboboxSelected>>", self.on_home_change)
        self.language_label = tk.Label(settings)
        self.language_label.pack(side="left", padx=(14, 2))
        self.language_combo = ttk.Combobox(settings, state="readonly", width=16,
                                           values=list(LANGUAGES.values()))
        self.language_combo.pack(side="left")
        self.language_combo.set(LANGUAGES[self.lang])
        self.language_combo.bind("<<ComboboxSelected>>", self.on_language_change)

        self.note_label = tk.Label(self.register_tab, anchor="e", justify="right")
        self.note_label.pack(fill="x", padx=8, pady=8)

        self.manual_heading = tk.Label(self.register_tab, anchor="e")
        self.manual_heading.pack(fill="x", padx=8, pady=(4, 2))
        manual_frame = tk.Frame(self.register_tab)
        manual_frame.pack(fill="both", expand=True, padx=8)
        self.manual_tree = ttk.Treeview(manual_frame, columns=("flag", "name", "ip"),
                                        show="headings", height=6)
        for col, width in (("flag", 50), ("name", 260), ("ip", 160)):
            self.manual_tree.column(col, width=width, anchor="center" if col != "name" else "w")
        manual_scroll = ttk.Scrollbar(manual_frame, orient="vertical",
                                      command=self.manual_tree.yview)
        self.manual_tree.configure(yscrollcommand=manual_scroll.set)
        self.manual_tree.pack(side="left", fill="both", expand=True)
        manual_scroll.pack(side="right", fill="y")
        self.manual_tree.bind("<Double-1>", lambda _e: self.edit_manual())
        manual_btns = tk.Frame(self.register_tab)
        manual_btns.pack(fill="x", padx=8, pady=8)
        self.edit_btn = tk.Button(manual_btns, command=self.edit_manual)
        self.edit_btn.pack(side="right")
        self.delete_btn = tk.Button(manual_btns, command=self.delete_manual)
        self.delete_btn.pack(side="right", padx=4)
        self.cancel_edit_btn = tk.Button(manual_btns, command=self.cancel_edit, state="disabled")
        self.cancel_edit_btn.pack(side="right")

        self.refresh_home_combo()
        self.refresh_country_filter()
        self.apply_language()
        self.populate_all()
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(300, self.apply_pending)

    def t(self, key, **fmt):
        text = TEXT.get(self.lang, TEXT["en"]).get(key) or TEXT["en"].get(key, key)
        return text.format(**fmt) if fmt else text

    # ---------- language / home country ----------
    def apply_language(self):
        rtl = self.lang in ("fa", "ar")
        anchor = "e" if rtl else "w"
        self.root.title(f"{self.t('title')} {__version__}")
        self.notebook.tab(self.test_tab, text=self.t("tab_test"))
        self.notebook.tab(self.register_tab, text=self.t("tab_register"))
        self.test_btn.config(text=self.t("test"))
        self.fast_btn.config(text=self.t("fastest"))
        self.slow_btn.config(text=self.t("slowest"))
        self.connect_btn.config(text=self.t("connect"))
        self.disconnect_btn.config(text=self.t("disconnect"))
        self.left_heading.config(text=self.t("world"), anchor=anchor)
        self.right_heading.config(text=f"{flag(self.home)} {self.t('home')} ({self.home})", anchor=anchor)
        self.filter_label.config(text=self.t("country"))
        for tree in (self.left_tree, self.right_tree):
            tree.heading("flag", text=self.t("flag"))
            tree.heading("name", text=self.t("name"))
            tree.heading("ip", text="IP")
            tree.heading("ms", text=self.t("time"))
        self.name_label.config(text=self.t("name_label"), anchor=anchor)
        self.ip_label.config(text=self.t("ip_label"), anchor=anchor)
        self.country_code_label.config(text=self.t("country_code"), anchor=anchor)
        self.name_entry.config(justify="right" if rtl else "left")
        self.register_btn.config(text=self.t("register"))
        self.update_btn.config(text=self.t("update"))
        self.home_label.config(text=self.t("home_country"))
        self.language_label.config(text=self.t("language"))
        self.note_label.config(text=self.t("note"), anchor=anchor,
                               justify="right" if rtl else "left")
        self.manual_heading.config(text=self.t("manual_list"), anchor=anchor)
        self.manual_tree.heading("flag", text=self.t("flag"))
        self.manual_tree.heading("name", text=self.t("name"))
        self.manual_tree.heading("ip", text="IP")
        self.edit_btn.config(text=self.t("edit"))
        self.delete_btn.config(text=self.t("delete"))
        self.cancel_edit_btn.config(text=self.t("cancel_edit"))
        if self.editing_ip:
            self.register_btn.config(text=self.t("save_changes"))
        self.status.config(anchor=anchor)
        self.result.config(anchor=anchor)
        self.refresh_country_filter(keep=True)
        self.populate_all()
        if self.applied:
            e = self.applied["entry"]
            self.set_status(self.t("connected", flag=flag(e["country"]), name=e["name"], ip=e["ip"]), "green")
        elif not self.selected:
            self.set_status(self.t("not_connected"), "red")

    def on_language_change(self, _event=None):
        chosen = self.language_combo.get()
        self.lang = next((code for code, name in LANGUAGES.items() if name == chosen), "fa")
        self.data["language"] = self.lang
        save_data(self.data)
        self.apply_language()

    def refresh_home_combo(self):
        codes = countries_from_data(self.data)
        self.home_combo["values"] = [country_label(c) for c in codes]
        self.home_combo.set(country_label(self.home))

    def on_home_change(self, _event=None):
        parts = self.home_combo.get().split()
        if len(parts) < 2:
            return
        self.home = parts[1].upper()
        self.data["home_country"] = self.home
        save_data(self.data)
        self.right, self.left = sides_from_data(self.data, self.home)
        self.filter_code = ""
        self.selected = None
        self.refresh_country_filter()
        self.apply_language()
        self.set_status(self.t("home_selected", flag=flag(self.home), code=self.home), "green")

    # ---------- display ----------
    def make_tree(self, parent, side):
        frame = tk.Frame(parent)
        frame.pack(fill="both", expand=True)
        tree = ttk.Treeview(frame, columns=("flag", "name", "ip", "ms"), show="headings", selectmode="browse")
        for col, width in (("flag", 52), ("name", 210), ("ip", 130), ("ms", 110)):
            tree.column(col, width=width, anchor="center" if col != "name" else "w", stretch=(col == "name"))
        tree.tag_configure("good", foreground="green")
        tree.tag_configure("bad", foreground="red")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        tree.bind("<<TreeviewSelect>>", lambda _e, s=side: self.on_select(s))
        tree.bind("<Double-1>", lambda _e: self.connect_selected())
        return tree

    def sorted_entries(self, entries):
        if not self.sort_mode:
            return list(entries)
        def key(e):
            ms = self.results.get(e["ip"], (None, None))[0]
            return (ms is None, ms if ms is not None else 0)
        return sorted(entries, key=key, reverse=(self.sort_mode == "desc"))

    def fill_tree(self, tree, side, entries):
        tree.delete(*tree.get_children())
        for e in self.sorted_entries(entries):
            ms = self.results.get(e["ip"], (None, None))[0] if e["ip"] in self.results else "—"
            tag = ""
            if ms != "—":
                tag = "good" if ms is not None and ms < 300 else "bad"
            tree.insert("", "end", iid=f"{side}:{e['ip']}",
                        values=(flag(e["country"]), e["name"], e["ip"],
                                f"{ms} ms" if isinstance(ms, int)
                                else (self.t("unreachable") if ms is None else ms)),
                        tags=(tag,) if tag else ())

    def visible_left(self):
        if not self.filter_code:
            return self.left
        return [e for e in self.left if e["country"] == self.filter_code]

    def on_filter(self, _event=None):
        chosen = self.country_filter.get()
        self.filter_code = "" if chosen == self.t("all") else chosen.split()[1]
        self.populate_left()

    def populate_left(self):
        visible = self.visible_left()
        self.fill_tree(self.left_tree, "left", visible)
        self.left_count.config(text=self.t("of_count", shown=len(visible), total=len(self.left)))

    def populate_all(self):
        self.populate_manual()
        self.populate_left()
        self.fill_tree(self.right_tree, "right", self.right)
        self.right_count.config(text=self.t("home_count", count=len(self.right)))

    def refresh_country_filter(self, keep=False):
        if not keep:
            self.filter_code = ""
        codes = sorted({e["country"] for e in self.left if e["country"]})
        self.country_filter["values"] = [self.t("all")] + [country_label(c) for c in codes]
        self.country_filter.set(country_label(self.filter_code) if self.filter_code in codes else self.t("all"))
        if self.filter_code not in codes:
            self.filter_code = ""

    def set_sort(self, mode):
        self.sort_mode = mode
        self.populate_all()

    def set_status(self, text, color="red"):
        self.status.config(text=text, fg=color)

    def clear_tick(self):
        if self.status.cget("text").startswith("✓") and not self.applied:
            self.set_status(self.t("not_connected"), "red")

    # ---------- select / connect ----------
    def on_select(self, side):
        tree = self.right_tree if side == "right" else self.left_tree
        other = self.left_tree if side == "right" else self.right_tree
        chosen = tree.selection()
        if not chosen:
            return
        if other.selection():
            other.selection_remove(other.selection())
        ip = chosen[0].split(":", 1)[1]
        pool = self.right if side == "right" else self.left
        self.selected = next((e for e in pool if e["ip"] == ip), None)
        if self.selected and not self.applied:
            e = self.selected
            self.set_status(self.t("selected", flag=flag(e["country"]), name=e["name"], ip=e["ip"]),
                            "darkorange")

    def connect_selected(self):
        if not self.selected:
            messagebox.showwarning("DNS", self.t("choose_first"))
            return
        self.connect(self.selected)

    def connect(self, chosen):
        if os.name != "nt":
            self.set_status(self.t("windows_only"), "red")
            return
        if not is_admin():
            if messagebox.askyesno(self.t("admin_title"), self.t("admin_msg")):
                with open(PENDING_PATH, "w", encoding="utf-8") as f:
                    json.dump(chosen, f, ensure_ascii=False)
                import ctypes
                args = "" if getattr(sys, "frozen", False) else f'"{os.path.abspath(__file__)}"'
                result = ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, args, APP_DIR, 1)
                if result > 32:  # elevated copy started
                    self.root.destroy()
                else:  # user declined the UAC prompt: stay open, DNS unchanged
                    try:
                        os.remove(PENDING_PATH)
                    except OSError:
                        pass
                    self.set_status(self.t("admin_denied"), "red")
            return
        try:
            if self.applied:
                info = self.applied
            else:
                iface = current_interface()
                info = {"index": iface["Index"], "alias": iface["Alias"],
                        "previous": iface.get("Dns") or [], "dhcp": bool(iface.get("Dhcp"))}
            set_dns(info["index"], [chosen["ip"]])
            info["entry"] = chosen
            self.applied = info
            self.set_status(self.t("connected", flag=flag(chosen["country"]),
                                   name=chosen["name"], ip=chosen["ip"]), "green")
        except Exception as exc:
            self.set_status(self.t("connect_failed", error=exc), "red")

    def disconnect(self):
        if not self.applied:
            self.set_status(self.t("not_connected"), "red")
            return
        try:
            set_dns(self.applied["index"], [] if self.applied["dhcp"] else self.applied["previous"])
            self.applied = None
            self.set_status(self.t("restored"), "red")
        except Exception as exc:
            self.set_status(self.t("restore_failed", error=exc), "red")

    def apply_pending(self):
        if os.path.exists(PENDING_PATH) and is_admin():
            try:
                with open(PENDING_PATH, encoding="utf-8") as f:
                    chosen = json.load(f)
                os.remove(PENDING_PATH)
                self.selected = chosen
                self.connect(chosen)
            except Exception:
                pass

    def on_close(self):
        if self.applied:
            try:
                set_dns(self.applied["index"], [] if self.applied["dhcp"] else self.applied["previous"])
            except Exception as exc:
                if not messagebox.askyesno(self.t("close_title"), self.t("close_msg", error=exc)):
                    return
        self.root.destroy()

    # ---------- test ----------
    def start_test(self):
        if self.busy:
            return
        host = self.url.get().strip().replace("https://", "").replace("http://", "").split("/")[0].split(":")[0]
        if not host:
            messagebox.showwarning("DNS", self.t("enter_url"))
            return
        entries = dedup(self.right + self.visible_left())
        self.busy = True
        self.test_btn.config(state="disabled")
        self.results = {}
        self.populate_all()
        self.set_status(self.t("testing", count=len(entries), host=host), "darkorange")
        threading.Thread(target=self._test_worker, args=(host, entries), daemon=True).start()

    def _test_worker(self, host, entries):
        done = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=128) as pool:
            futures = {pool.submit(query_dns, e["ip"], host): e for e in entries}
            for future in concurrent.futures.as_completed(futures):
                e = futures[future]
                ms, resolved = future.result()
                self.results[e["ip"]] = (ms, resolved)
                done += 1
                if done % 100 == 0 or done == len(entries):
                    self.root.after(0, self._test_progress, done, len(entries))
        self.root.after(0, self._test_done, host)

    def _test_progress(self, done, total):
        self.set_status(self.t("progress", done=done, total=total), "darkorange")

    def _test_done(self, host):
        self.busy = False
        self.test_btn.config(state="normal")
        good = [(ms, ip) for ms, ip in self.results.values() if ms is not None]
        if good:
            _ms, resolved = min(good)
            self.result.config(text=self.t("site_ip", host=host, ip=resolved))
        else:
            self.result.config(text=self.t("no_answer", host=host))
        self.populate_all()
        if not self.applied:
            self.set_status(self.t("test_done", good=len(good), total=len(self.results)), "green")

    # ---------- register / update ----------
    def add_dns(self):
        name, ip = self.name_entry.get().strip(), self.ip_entry.get().strip()
        country = self.country_entry.get().strip().upper() or self.home
        if not name or not ip:
            self.set_status(self.t("both_required"), "red")
            return
        try:
            if ipaddress.ip_address(ip).version != 4:
                raise ValueError
        except ValueError:
            self.set_status(self.t("invalid_ip"), "red")
            return
        custom = normalize(self.data.get("custom"))
        others = {e["ip"] for e in custom if e["ip"] != self.editing_ip}
        if ip in others:
            self.set_status(self.t("duplicate_ip"), "red")
            return
        editing = self.editing_ip is not None
        if editing:
            custom = [entry(name, ip, country) if e["ip"] == self.editing_ip else e
                      for e in custom]
        else:
            custom.append(entry(name, ip, country))
        self.data["custom"] = custom
        save_data(self.data)
        self.editing_ip = None
        self.cancel_edit_btn.config(state="disabled")
        self.register_btn.config(text=self.t("register"))
        self.right, self.left = sides_from_data(self.data, self.home)
        self.refresh_country_filter(keep=True)
        self.populate_all()
        self.name_entry.delete(0, "end")
        self.ip_entry.delete(0, "end")
        self.country_entry.delete(0, "end")
        key = "edited_saved" if editing else "added_saved"
        self.set_status(self.t(key, flag=flag(country), name=name, ip=ip), "green")

    # ---------- manual (custom) entries: edit / delete ----------
    def populate_manual(self):
        if not hasattr(self, "manual_tree"):
            return
        selected = self.manual_tree.selection()
        self.manual_tree.delete(*self.manual_tree.get_children())
        for e in normalize(self.data.get("custom")):
            self.manual_tree.insert("", "end", iid=e["ip"],
                                    values=(flag(e["country"]), e["name"], e["ip"]))
        if selected and self.manual_tree.exists(selected[0]):
            self.manual_tree.selection_set(selected[0])

    def _chosen_manual(self):
        chosen = self.manual_tree.selection()
        if not chosen:
            self.set_status(self.t("choose_manual"), "red")
            return None
        return next((e for e in normalize(self.data.get("custom"))
                     if e["ip"] == chosen[0]), None)

    def edit_manual(self):
        e = self._chosen_manual()
        if not e:
            return
        self.editing_ip = e["ip"]
        for widget, value in ((self.name_entry, e["name"]), (self.ip_entry, e["ip"]),
                              (self.country_entry, e["country"])):
            widget.delete(0, "end")
            widget.insert(0, value)
        self.register_btn.config(text=self.t("save_changes"))
        self.cancel_edit_btn.config(state="normal")
        self.name_entry.focus_set()

    def cancel_edit(self):
        self.editing_ip = None
        self.cancel_edit_btn.config(state="disabled")
        self.register_btn.config(text=self.t("register"))
        for widget in (self.name_entry, self.ip_entry, self.country_entry):
            widget.delete(0, "end")

    def delete_manual(self):
        e = self._chosen_manual()
        if not e:
            return
        if not messagebox.askyesno(self.t("delete_title"),
                                   self.t("delete_msg", name=e["name"], ip=e["ip"])):
            return
        self.data["custom"] = [c for c in normalize(self.data.get("custom"))
                               if c["ip"] != e["ip"]]
        save_data(self.data)
        if self.editing_ip == e["ip"]:
            self.cancel_edit()
        if self.selected and self.selected["ip"] == e["ip"]:
            self.selected = None
        self.right, self.left = sides_from_data(self.data, self.home)
        self.refresh_country_filter(keep=True)
        self.populate_all()
        self.set_status(self.t("deleted_saved", name=e["name"], ip=e["ip"]), "green")

    def start_update(self):
        if self.busy:
            return
        self.busy = True
        self.update_btn.config(state="disabled")
        self.set_status(self.t("fetching"), "darkorange")
        threading.Thread(target=self._update_worker, daemon=True).start()

    def _update_worker(self):
        try:
            request = urllib.request.Request(VALID_URL, headers={"User-Agent": "dns-tester"})
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.load(response)
            home_entries, foreign, countries = parse_valid(payload, self.home)
            self.root.after(0, self._update_done, home_entries, foreign, countries, None)
        except Exception as exc:
            self.root.after(0, self._update_done, [], [], [], exc)

    def _update_done(self, home_entries, foreign, countries, error):
        self.busy = False
        self.update_btn.config(state="normal")
        if error is not None:
            self.set_status(self.t("no_access", error=error), "red")
            return
        old_ips = {e["ip"] for e in normalize(self.data.get("valid"))}
        fetched = home_entries + foreign
        # home may have changed while fetching; recount for the current home country
        home_count = sum(1 for e in fetched if e["country"] == self.home)
        added = len({e["ip"] for e in fetched} - old_ips)
        self.data["valid"] = fetched
        self.data["countries"] = countries
        self.data["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        save_data(self.data)
        self.right, self.left = sides_from_data(self.data, self.home)
        self.refresh_home_combo()
        self.refresh_country_filter()
        self.populate_all()
        if old_ips and added == 0:
            text = self.t("up_to_date", total=len(fetched), home=home_count)
        elif old_ips:
            text = self.t("added_count", added=added, total=len(fetched), home=home_count)
        else:
            text = self.t("fetched", total=len(fetched), home=home_count)
        self.set_status(text, "green")


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
