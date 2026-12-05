"""Interactive Homelet setup, review, apply and rollback."""
from __future__ import annotations
import argparse
import fcntl
import getpass
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from . import core

LABELS={'dots':'Дотсы Hyprland / Waybar / Kitty / Fuzzel / Mako', 'zen':'Zen + темы сайтов',
        'firefox':'Firefox + темы сайтов','clion':'Тема CLion','rustrover':'Тема RustRover',
        'telegram':'Темы Telegram Desktop и Android','android':'DevWidgets APK','sddm':'Тема экрана входа SDDM (sudo)'}


def ask(prompt, default=''):
    result=input(f'{prompt}'+(f' [{default}]' if default!='' else '')+': ').strip()
    return default if not result else result


def yes(prompt, default=False):
    while True:
        answer=ask(prompt+' (y/n)', 'y' if default else 'n').lower()
        if answer in ('y','yes','д','да'): return True
        if answer in ('n','no','н','нет'): return False
        print('Введите y или n.')


def number(prompt, default, minimum, maximum, integer=True):
    while True:
        try:
            value=(int if integer else float)(ask(prompt,str(default)))
            if minimum<=value<=maximum:return value
        except ValueError: pass
        print(f'Нужно число от {minimum} до {maximum}.')


def optional(prompt, default=''):
    value=ask(prompt+' ("-" — отключить)',default)
    return '' if value=='-' else value


def choose_profile(browser, previous=''):
    found=core.profile_candidates(browser)
    print(f'\nПрофиль {browser}:')
    for index,path in enumerate(found,1):print(f'  {index}. {path}')
    print('  0. Только подготовить архив; подключить профиль позднее')
    if not found:print('Профилей пока нет. После установки запустите браузер один раз и повторите Homelet для этого компонента.')
    while True:
        value=ask('Номер или полный путь из about:support',previous if previous else ('1' if len(found)==1 else '0'))
        if value=='0':return None
        if value.isdigit() and 1<=int(value)<=len(found):return str(found[int(value)-1])
        path=Path(value).expanduser()
        if (path/'prefs.js').is_file():return str(path.resolve())
        print('Нужна папка профиля с prefs.js.')


def wizard(saved, config, dots_only=False):
    print('\nHomelet — тёмные темы и персональные дотсы\n')
    if dots_only:
        components=['dots']
    else:
        print('Шаг 1/5 · Компоненты')
        for i,name in enumerate(core.COMPONENTS,1):print(f'  {i}. {LABELS[name]}')
        default=' '.join(str(core.COMPONENTS.index(c)+1) for c in saved.get('components',['dots','zen','clion','rustrover','telegram','android']))
        while True:
            try:
                indices=[int(v) for v in ask('Номера через пробел',default).replace(',',' ').split()]
                if not indices or any(i<1 or i>len(core.COMPONENTS) for i in indices):raise ValueError()
                components=list(dict.fromkeys(core.COMPONENTS[i-1] for i in indices));break
            except ValueError:print('Выберите номера из списка.')
    plan={'version':1,'components':components}
    print('\nШаг 2/5 · Ваши данные (пустые поля отключают соответствующие проверки)')
    prior=saved.get('user',{})
    github,host,port=core.validate_user(prior.get('github',''),prior.get('host',''),prior.get('port',22))
    agent_url,agent_token='',''
    if 'android' in components:print('В DevWidgets данные задаются на телефоне в GitHub and server settings; APK общий для всех.')
    while 'dots' in components:
        try:
            github=optional('GitHub username',prior.get('github',''))
            host=optional('Имя сервера или IP без протокола/порта',prior.get('host',''))
            port=number('TCP-порт',prior.get('port',22),1,65535) if host else 22
            agent_default=(prior.get('agent_url') or f'http://{host}:8787') if host else ''
            agent_url=optional('URL агента метрик (http://сервер:8787)',agent_default)
            agent_token=(getpass.getpass('Токен агента (Enter — сохранить, - — удалить): ').strip() or prior.get('agent_token','')) if agent_url else ''
            if agent_token=='-':agent_token=''
            github,host,port=core.validate_user(github,host,port);break
        except (ValueError,UnicodeError) as error:print(error)
    if agent_url and not agent_token:
        print('Агент по умолчанию требует токен; пустой подойдёт только с AGENT_ALLOW_ANONYMOUS=1.')
    plan['user']={'github':github,'host':host,'port':port,
                  'agent_url':agent_url,'agent_token':agent_token}
    plan['weather']=saved.get('weather');plan['monitor']=saved.get('monitor')
    weather_enabled='dots' in components and yes('Показывать погоду?',bool(saved.get('weather')))
    if not weather_enabled:plan['weather']=None
    if weather_enabled and (not saved.get('weather') or yes('Изменить сохранённый город и координаты?',False)):
        weather=saved.get('weather') or {}
        plan['weather']={'city':ask('Название города',weather.get('city','')),
                         'latitude':number('Широта',weather.get('latitude',0),-90,90,False),
                         'longitude':number('Долгота',weather.get('longitude',0),-180,180,False)}
    monitor_enabled='dots' in components and yes('Задать масштаб конкретного монитора? Без настройки — preferred / scale 1',bool(saved.get('monitor')))
    if 'dots' in components:plan['monitor']=None
    if monitor_enabled:
        monitor=saved.get('monitor') or {}
        plan['monitor']={'name':ask('Имя выхода из hyprctl monitors (например eDP-1)',monitor.get('name','')),
                         'scale':number('Масштаб',monitor.get('scale',1),0.5,4,False)}
    print('\nШаг 3/5 · Программы и рабочие столы')
    plan['browser']=saved.get('browser','zen');plan['file_manager']=saved.get('file_manager','nautilus')
    while 'dots' in components:
        plan['browser']=ask('Браузер для Super+F и запуска сессии: zen / firefox',saved.get('browser','zen')).lower()
        if plan['browser'] in ('zen','firefox'):break
    while 'dots' in components:
        plan['file_manager']=ask('Файловый менеджер: nautilus / thunar / dolphin',saved.get('file_manager','nautilus')).lower()
        if plan['file_manager'] in ('nautilus','thunar','dolphin'):break
    plan['session']=saved.get('session',core.default_session(plan['browser']))
    if plan['browser']!=saved.get('browser',plan['browser']):
        plan['session']=[dict(row,name=('Zen' if plan['browser']=='zen' else 'Firefox')) if row['name'] in ('Zen','Firefox') else row for row in plan['session']]
    if 'dots' in components and yes('Настроить список программ кнопки </> и номера столов?',False):
        rows=[]
        previous={row['name']:row['workspace'] for row in plan['session']}
        for row in core.default_session(plan['browser']):
            if yes('Включить '+row['name']+'?',row['name'] in previous):
                rows.append({'name':row['name'],'workspace':number('Рабочий стол',previous.get(row['name'],row['workspace']),1,99)})
        plan['session']=rows
    print('\nШаг 4/5 · Профили приложений')
    plan['profiles']={};plan['ide_versions']={}
    for browser in ('zen','firefox'):
        if browser in components:
            plan['profiles'][browser]=choose_profile(browser,(saved.get('profiles',{}).get(browser) or ''))
    for component,product in [('clion','CLion'),('rustrover','RustRover')]:
        if component not in components:continue
        versions=core.ide_versions(product,config)
        print(f'{product}: '+(', '.join(versions) if versions else 'профиль IDE пока не создан'))
        if versions:
            selected=ask('Каталог версии для установки плагина ("-" — только архив)',versions[-1])
            if selected!='-':plan['ide_versions'][component]=selected
    print('\nШаг 5/5 · Зависимости и применение')
    plan['packages']=bool(set(components)-{'android'}) and yes('Установить недостающие зависимости через pacman (при необходимости с полным обновлением системы)?',True)
    plan['install_apps']=plan['packages'] and yes('Также установить выбранные программы, если их нет? Zen/IDE могут потребовать yay/AUR',True)
    plan['services']='dots' in components and yes('Включить NetworkManager и Bluetooth как системные сервисы? Используйте только если они нужны этой системе',False)
    plan['reload']='dots' in components and yes('После установки перезагрузить работающие Waybar/Mako и конфиг Hyprland?',False)
    return core.validate_plan(plan)


def review(plan,config,data,state):
    print('\nПлан Homelet')
    print('  Компоненты:',', '.join(plan['components']))
    print('  GitHub:',plan['user']['github'] or 'выключен')
    print('  Сервер:',f"{plan['user']['host']}:{plan['user']['port']}" if plan['user']['host'] else 'выключен')
    agent=plan['user'].get('agent_url')
    print('  Агент метрик:',f"{agent} ({'токен задан' if plan['user'].get('agent_token') else 'без токена'})" if agent else 'выключен')
    print('  Конфиги:',config)
    print('  Персональные файлы:',data/'homelet')
    print('  Резервные копии:',state/'backups')
    if 'dots' in plan['components']:
        print('  Будут заменены с резервной копией:',', '.join(str(config/name) for name in ('hypr','waybar','fuzzel','mako','kitty','fastfetch')))
        print('  Сессия:',', '.join(f"{row['workspace']}: {row['name']}" for row in plan['session']))
        weather=plan.get('weather');monitor=plan.get('monitor')
        print('  Погода:',f"{weather['city']} ({weather['latitude']}, {weather['longitude']})" if weather else 'выключена')
        print('  Монитор:',f"{monitor['name']}, scale {monitor['scale']}" if monitor else 'авто, preferred / scale 1')
    if 'android' in plan['components']:print('  DevWidgets: общий APK; ник и сервер вводятся в приложении на телефоне.')
    for browser,profile in plan.get('profiles',{}).items(): print(f'  {browser}: {profile or "только архив"}')
    for ide,version in plan.get('ide_versions',{}).items():print(f'  Плагин {ide}: {data}/JetBrains/{version}/plugins')
    if plan.get('packages'):
        official,aur=core.packages(plan)
        print('  pacman: проверка зависимостей; недостающие пакеты через sudo pacman -Syu --needed')
        print('   ', ' '.join(official) or '(нет)')
        print('  AUR через yay:', ' '.join(aur) or '(нет)')
        if aur and not shutil.which('yay'):print('  yay будет собран из aur.archlinux.org/yay.git с просмотром PKGBUILD и подтверждением.')
    if 'sddm' in plan['components']:print('  sudo: установка темы SDDM и выбор её в /etc/sddm.conf.d; служба SDDM не включается.')
    if plan.get('services'):print('  sudo systemctl enable --now NetworkManager.service bluetooth.service')
    print('  Исходники и личные данные других пользователей не изменяются.')


def check_closed(plan):
    process_names=[]
    for browser,path in plan.get('profiles',{}).items():
        if path: process_names += ['zen','zen-bin'] if browser=='zen' else ['firefox','firefox-bin']
    for ide in plan.get('ide_versions',{}): process_names.append(ide)
    if shutil.which('pgrep'):
        for name in process_names:
            if subprocess.run(['pgrep','-u',str(os.getuid()),'-x',name],stdout=subprocess.DEVNULL).returncode==0:
                raise RuntimeError(f'Закройте {name} перед изменением его профиля. Затем повторите Homelet.')


def apply(plan,config,data,state,settings_name='settings.json'):
    check_closed(plan)
    artifacts=core.artifact_files(plan['components']) # fail before package changes if the checkout is incomplete
    for browser,profile in plan.get('profiles',{}).items():
        if profile:core.browser_profile(browser,profile)
    core.install_packages(plan)
    check_closed(plan)
    tx=core.Transaction(state)
    staging=data/'homelet'/'releases'/tx.backup.name
    staging.mkdir(parents=True,mode=0o700)
    instructions=[]
    try:
        if 'dots' in plan['components']:
            dots=staging/'config';core.prepare_dots(plan,dots);core.validate_hypr(dots)
            for name in ('hypr','waybar','fuzzel','mako','kitty','fastfetch'):tx.link(config/name,dots/name)
            instructions.append('Дотсы установлены. Войдите в сессию Hyprland заново для запуска всех компонентов.')
        for browser,profile in plan.get('profiles',{}).items():
            if browser not in plan['components']:continue
            if profile:
                core.install_browser(browser,profile,tx)
                instructions.append(f'{browser}: CSS подключён; запустите браузер и включите встроенную тёмную тему.')
            else:instructions.append(f'{browser}: архив подготовлен. Запустите браузер один раз, затем повторите Homelet и выберите его профиль.')
        for component,version in plan.get('ide_versions',{}).items():
            if component not in plan['components']:continue
            core.install_ide(component,version,data,tx)
            instructions.append(f'{component}: плагин установлен. После запуска выберите Monochrome Dark в Appearance и Editor → Color Scheme.')
        bundle=staging/'files'
        for source in artifacts:
            target=bundle/source.parent.parent.name/source.name
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
        for component in ('clion','rustrover'):
            if component in plan['components'] and component not in plan.get('ide_versions',{}):
                instructions.append(f'{component}: ZIP плагина и ICLS подготовлены. Установите ZIP через Plugins → Install Plugin from Disk, затем выберите тему и схему.')
        if 'telegram' in plan['components']:instructions.append('Telegram: отправьте .tdesktop-theme / .attheme в Избранное и примените тему в нужном клиенте.')
        if 'android' in plan['components']:instructions.append('DevWidgets: передайте APK на Android, установите, откройте GitHub and server settings и заполните свои данные. Для Dev/Life отдельно разрешите Do Not Disturb access.')
        (staging/'NEXT-STEPS.txt').write_text('\n'.join(instructions)+'\n')
        tx.write(state/settings_name,json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
        tx.link(data/'homelet/current',staging)
        tx.commit()
    except BaseException:
        tx.undo()
        raise
    # Privileged optional actions are separate from user-file rollback.
    failures=[]
    if 'sddm' in plan['components']:
        try:core.run(['sudo','bash',core.ROOT/'dots/hyprland/install-sddm.sh'])
        except (OSError,subprocess.SubprocessError):
            failures.append('Тема SDDM не применена; повторите sudo bash dots/hyprland/install-sddm.sh.')
    if plan.get('services'):
        try:core.run(['sudo','systemctl','enable','--now','NetworkManager.service','bluetooth.service'])
        except (OSError,subprocess.SubprocessError):failures.append('Не удалось включить сервисы. Проверьте NetworkManager и bluetooth через systemctl.')
    if plan.get('reload'):
        for argv in [['hyprctl','reload'],['makoctl','reload'],['pkill','-USR2','-u',str(os.getuid()),'-x','waybar']]:
            try:core.run(argv,capture_output=True,text=True,timeout=10)
            except (OSError,subprocess.SubprocessError):print('Не удалось выполнить '+ ' '.join(argv)+'. Войдите в сессию заново.')
    print('\nHomelet: пользовательские файлы установлены.')
    print('Готовые файлы:',bundle)
    print('Резервная копия:',tx.backup)
    for instruction in instructions:print(' • '+instruction)
    print('Откат: python3 homelet.py --restore')
    if failures:
        with (staging/'NEXT-STEPS.txt').open('a') as f:f.write('\nНе завершено:\n'+'\n'.join(failures)+'\n')
        raise RuntimeError('Пользовательские файлы установлены, но системные шаги не завершены: '+' '.join(failures))
    return tx.backup


def main(argv=None, dots_only=False):
    parser=argparse.ArgumentParser(description='Homelet — пошаговая установка тем и персональных дотсов')
    parser.add_argument('--update',action='store_true',help='Применить сохранённые настройки без повторного мастера')
    parser.add_argument('--plan',type=Path,help='Загрузить ранее сохранённый JSON-план вместо мастера')
    parser.add_argument('--dry-run',action='store_true',help='Показать план, ничего не устанавливать')
    parser.add_argument('--yes',action='store_true',help='Применить JSON-план без заключительного вопроса; pacman/yay сохраняют свои подтверждения')
    parser.add_argument('--restore',nargs='?',const='last',help='Восстановить последнюю или указанную резервную копию пользовательских файлов')
    parser.add_argument('--list-profiles',action='store_true',help='Показать найденные профили браузеров')
    parser.add_argument('--config-dir',type=Path,default=Path(os.environ.get('XDG_CONFIG_HOME',str(Path.home()/'.config'))))
    parser.add_argument('--data-dir',type=Path,default=Path(os.environ.get('XDG_DATA_HOME',str(Path.home()/'.local/share'))))
    parser.add_argument('--state-dir',type=Path,default=Path(os.environ.get('XDG_STATE_HOME',str(Path.home()/'.local/state')))/'homelet')
    args=parser.parse_args(argv)
    config,data,state=[p.expanduser().absolute() for p in (args.config_dir,args.data_dir,args.state_dir)]
    os.umask(0o077)
    try:
        if args.list_profiles:
            for browser in ('zen','firefox'):
                print(browser+':')
                for p in core.profile_candidates(browser):print(' ',p)
            return
        if args.restore:
            backup=Path((state/'last-backup').read_text().strip()) if args.restore=='last' else Path(args.restore).expanduser()
            if not backup.is_dir():raise ValueError('Не найдена резервная копия.')
            if (backup/'restored').exists():raise ValueError('Эта резервная копия уже восстановлена.')
            print('Восстановление пользовательских файлов из',backup)
            if args.dry_run:return
            if not args.yes and not yes('Выполнить откат? Пакеты и системные сервисы не удаляются',False):return
            state.mkdir(parents=True,exist_ok=True,mode=0o700)
            with (state/'installer.lock').open('a') as lock:
                try:fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:raise RuntimeError('Другой Homelet уже выполняет установку.')
                core.restore(backup)
            print('Файлы восстановлены. Перезапустите затронутые приложения/сессию.');return
        if os.geteuid()==0 and not args.dry_run:raise ValueError('Запустите Homelet обычным пользователем, без sudo. Он сам запросит sudo для пакетов.')
        saved={}
        if (state/'settings.json').is_file():saved=json.loads((state/'settings.json').read_text())
        settings_name='dots-settings.json' if dots_only else 'settings.json'
        if dots_only and (state/settings_name).is_file():
            saved=json.loads((state/settings_name).read_text())
        if args.update and args.plan:raise ValueError('--update и --plan несовместимы.')
        if args.update:
            if not saved:raise ValueError('Сначала запустите установщик без --update.')
            plan=saved
        else:
            plan=json.loads(args.plan.read_text()) if args.plan else wizard(saved,config,dots_only)
        if dots_only:
            plan.update(components=['dots'],profiles={},ide_versions={})
        core.validate_plan(plan)
        # Normalize defaults for saved/noninteractive plans.
        plan.setdefault('browser','zen');plan.setdefault('file_manager','nautilus');plan.setdefault('session',core.default_session(plan['browser']))
        for browser in ('zen','firefox'):
            if browser in plan['components']:plan.setdefault('profiles',{}).setdefault(browser,None)
        core.validate_plan(plan);review(plan,config,data,state)
        if args.dry_run:
            print('\nПроверка плана завершена. Файлы, пакеты и сессия не изменены.');return
        if not args.yes and not yes('Применить этот план?',False):return
        state.mkdir(parents=True,exist_ok=True,mode=0o700)
        with (state/'installer.lock').open('a') as lock:
            try:fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:raise RuntimeError('Другой Homelet уже выполняет установку.')
            apply(plan,config,data,state,settings_name)
    except (OSError,ValueError,KeyError,TypeError,RuntimeError,subprocess.SubprocessError) as error:
        parser.exit(1,f'Homelet: {error}\n')
    except (KeyboardInterrupt,EOFError):
        parser.exit(130,'\nHomelet отменён.\n')
