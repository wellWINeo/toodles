"""Role and contrast evidence from one request and one natural-language schema.

Each line groups mutually contrasting readings of a property. A word shared
between two descriptions is weak evidence when another property disagrees.
No tool IDs, menu metadata, or argument values enter the comparison.
"""
from functools import lru_cache
import re

# '/' separates values of one dimension, '_' joins a phrase and '*' allows
# inflection. Keep orthogonal properties in different rows: an image can be
# vertical and dark, a payment can be pending and incoming at the same time.
_MOTION = """
inward* inside fold_in fold_*_in tuck* close_up складыв* сложи* внутрь прижм* прижать сворач* сверн*/outward* outside unfold* fold_out fold_*_out extend* наружу разлож* раскладыв* расправ* разверн*
clockwise по_часовой/counterclockwise anti_clockwise anticlockwise против_часовой
horizontal* across горизонт*/vertical* вертикал*
north* север*/south* южн* юг*/west* запад*/east* восточн* восток*
left leftmost левый левую левого левой слева налево/rightmost right_hand right_side turn_right правый правую правого правой справа направо
top upper above higher_than верхн* вверху сверху выше/bottom lower_edge below underneath нижн* внизу снизу ниже
front frontward* facing_forward передн* спереди/rear back_side behind задн* сзади
ascent climb* uphill подъем* восхожд* в_гору/descent downhill descend* спуск* с_горы
forward* ahead skip* fast_forward later вперед* позднее позже/rewind* backward* back earlier назад* раньше вернуться
beginning start_of first_frame начало начал* сначала/end_of final_frame конец конца в_конце
origin starting_point source_city откуда начальная исходная/destination end_point куда назначен* конечн*
arriv* inbound landing* reaches прилет* прибы* посадк* входящ*/depart* outbound take_off leaving leaves отбы* вылет* отправлен* уезж* отходит исходящ*
sunrise dawn daybreak sun_come_up sun_rise* sun_rose восход* рассвет* взойдет встает взошл*/sunset dusk sundown sun_goes_down sun_set* sun_dip* закат* заход* сядет заходит
weekday* working_day* workday* business_day* school_day* monday_to_friday будн* рабоч*_дни учебн*_дни/weekend* saturday* sunday* days_off выходн* суббот* воскресен*
yesterday last_night вчера*/today tonight сейчас сегодня*/tomorrow завтра*
past prior last previous recent* just_happened already прош* предыдущ* последн* вчера*/upcoming next future following ближайш* следующ* предстоящ* будущ*
before beforehand ahead_of prior_to перед заранее/after afterwards following после
before beforehand countdown self_timer shutter_lag timer_delay задержк* автоспуск* отсчет* перед_съем* перед_фото* таймер_съем*/between spacing apart gap* successive промежут* между шаг_в серийной_съем* период_съем* интервальн*_съем*
hourly every_hour почас* каждый_час/daily day_by_day every_day everyday кажд*_день ежедн*/weekly every_week кажд*_недел* еженедел*/monthly every_month кажд*_месяц ежемесяч*/annually yearly annual* раз_в_год ежегод*
once one_time single_use разово однократ* один_раз/repeat* regularly recurring periodically регулярн* периодич* многократ* постоянно
fixed absolute exact* ровно точно/increment* relative* by_another относительно дополнительно
temporary temporarily for_now short_term временн* ненадолго/permanent* forever always permanently навсегда постоянно*
automatic* auto auto_* самостоятельно автоматич* самостоят*/manual* by_hand вручную ручн*
"""

_DIMENSIONS = """
width wide wider horizontally ширин* широк* по_горизонтали/height high tall vertically высот* высок* по_вертикали/depth deep глубин*/length long длина длины длину
radius radii радиус*/diameter диаметр*/circumference длин*_окружност*/side_length сторон* длин*_сторон*
area square_feet square_met* площадь* объем_площади/perimeter периметр*/volume_in_liters cubic* объем*
distance how_far mileage расстояни* пробег* километр_пути/duration how_long travel_time time_it_takes how_much_time длительн* продолжительн* сколько_длит* сколько_заним*/speed velocity pace скорост* темп*
speed faster slower kph mph belt_speed скорост* быстрее медленнее/incline slope gradient elevation_angle tilt наклон* уклон* угол_подъем*
mass weight weigh* grams kilograms weight_in* масс* вес* грамм*/height stature рост высот*/age old_is how_old возраст* лет
high altitude elevation sea_level above_sea height высот* высок* над_уровн*/country nation* located_in находится_в в_какой_стране стран*
position rank* standing* league_table place_in место_в позици* строчк* турнирн* таблиц*/match kick_off kickoff next_game fixture матч* игр*_будет следующ*_игр* встреч*_команд*
capacity free_space space_left available_space свободн*_мест* емкост*/used_space space_used занят*_мест* заполненн*
balance remaining left_in left_to_spend funds_left остаток остатк* баланс* остал* доступн*_средств*/payment* paid spent purchase* last_transaction оплат* платеж* покупк* потратил* списан*/statement* выписк*
price cost fare fee charge_for how_much_does стоимость цен* тариф* сколько_стоит/time_of what_time when departure_time когда во_сколько время_отправл*/quantity how_many count_of количеств* число_мест
temperature celsius fahrenheit degrees температур* цельси* фаренгейт*/humidity humid* влажност*/pressure barometer давлен*/precipitation rain* snow* осадк* дожд* снег*
humidity desired_humidity moisture влажност*/mist* output sprayer vapor steam intensity fog туман* мощност* интенсивност* распыл* парообраз*
brightness luminance bright* dim яркост* ярче тускл*/contrast контраст*/saturation насыщенн*/sharpness sharp* резкост*/hue tint оттен* тон_цвета
bass low_frequencies бас* низк*_частот*/treble high_frequencies верхн*_частот* высок*_частот*/balance баланс*/volume loud* громк* тише громче
volume loud* громк* громче тише/speed pace tempo playback_rate скорост* темп*/pitch тональн* высота_тона
protein протеин* белк* белок/calorie* kcal energy_content калори* килокалор*/fat жир*/carbs carbohydrates углевод*
sum sums total add_up altogether combined сумма сумм* всего итог* сложи* в_сумме/average* mean arithmetic_mean средн* усредн*/median медиан*/minimum smallest min минимум* наименьш*/maximum largest max максимум* наибольш*
multiply product_of times умнож* произведени*/divide quotient делени* раздел* частное/subtract difference выч* разниц*/add_up sum addition сложени* сложи* сумм*
square_root sqrt root квадратн*_корен* корень корн*/squared square_of second_power second_degree в_квадрат* возвес* квадрат_числа
letter* spell* character* букв* побуквен* символ*/syllable* слог*/word_count number_of_words количеств*_слов
circle* circular radius round окружност* круг круги круга радиус*/square* квадрат* сторон*_квадрат*/rhombus diamond ромб*/semicircle полукруг* полуокруж*/triangle* треугольн*/rectangle* прямоугол*/ellipse* oval* эллипс* овал*
start_time begins onset время_начала начало_сеанс*/end_time ends окончан* время_завершен*/duration how_long длительн* продолжител*
"""

_CHANNELS = """
train* rail* subway* поезд* железнодорож* электрич* метро/bus buses coach* автобус* маршрутка/tram* трамва*/flight* plane* aircraft авиарейс* рейс* самолет*/ferry ship boat паром* теплоход* корабл*
walk* on_foot pedestrian* пеш* ногами/drive driving car cars motor* automobile* машин* автомобил* авто/bike* cycling bicycle велосипед*
recording record voice_recorder запис* диктофон*/playback replay playing_back listen_to_recording прослуш* воспроизвед*
music song* tune* track* media* playback песн* музык* трек* медиа*/call* conversation* other_person voice_chat speaking разговор* собеседник* звон* вызов*/ringtone* ringer* рингтон* мелоди*_звон*
microphone* mic audio_capture record_audio микрофон* запись_звука/location geolocation position_tracking gps coordinates whereabouts геопозиц* геоданн* местополож* координат*/camera* video_capture камер* видеозапис*/contacts address_book контакт* адресн*_книг*
audio sound* voice* music* recording* звук* аудио* голос* музык* запис*_звука/video* movie* film* видео* фильм* ролик*/image* picture* photo* shot* camera кадр* сним* фото* изображен* картинк* камер*
document* text_file* pdf документ*/folder* director* папк* каталог_файл*/application* apps app приложен* программ*/photo* image* изображен* фотограф* фото
audio* audiobook* аудиокниг* голосов*/printed* paper* бумажн* печатн*/ebook* e_book электронн*_книг*
headphone* headset earphone* earbud* наушник* гарнитур*/speaker* loudspeaker* динамик* колонк*/microphone* mic микрофон*
cellular mobile_data sim_card мобильн*_данн* сотов*/wifi wi_fi wireless_network вайфай*/bluetooth блюту*/ethernet wired_network проводн*
email* mail* mailbox почт* письм*/sms text_message* смс/chat* group_chat чат* групп*_мессенджер*/phone_call* voice_call* телефонн*_звон*
website* browser* internet web_page* сайт* браузер* веб*/mobile_app* приложени*/desktop* рабоч*_стол*
file* document* файл* документ*/message* сообщен*/contact_list contact_info контакт*_данн*/event* meeting* событи* встреч*
playlist* плейлист*/album* альбом*/song* track* песн* трек*/artist* singer* исполнит* артист* пев* поет
lyric* words_of текст_пес* слова_пес*/identify* recogniz* artist* singer* title name_of who_sing* who_is_singing определи* распозн* исполнит* названи* называется поет
ingredient* groceries supplies what_do_i_need what_is_needed what_you_need продукт* ингредиент* что_нужно состав_блю*/instruction* steps directions how_to how_do_i_make how_do_i_cook step_by_step инструкц* шаг* по_шаг* как_приготов* рецепт_по*
training exercise* workout* recovery sets active_interval* interval_training rest_period* трениров* упражн* подход* нагрузк* отдых* перерыв*/photo* picture* shot* exposure* shutter* camera* photography камер* фото* кадр* съем* сним* автоспуск*
read_receipt* read_status read_report* seen_status прочтени* прочитан* чтени*_сообщ*/online* presence last_seen статус*_в_сети в_сети онлайн*
posting post send_messages send_a_message write_message* send_message* messaging отправ*_сообщ* писа*_сообщ* писать/invite* invitation* add_people add_new_people add_members приглаш* добав*_людей добав*_нов* добав*_участник*
automatic_pause auto_pause autopause rest_on_stop pausing pause* автопауз* пауз* остановк*/gps route* path track_my record_*_route геопозиц* координат* маршрут* путь трек*
concert* live_music performance_of_music концерт* живая_музыка музыкальн*_выступ*/theater theatre play* drama* театр* спектакл* постановк*
weight mass gram* вес грамм* масс*/length width height distance длин* ширин* высот* расстоян*/temperature температур*
km kilometers kilometres километр*/miles mile миля миль мили
kilograms kg килограмм*/pounds lbs фунт*
celsius цельси*/fahrenheit фаренгейт*
sunrise sunset dawn dusk солнц* закат* восход*/weather temperature rain* cloudy storms погод* облач* температур* дожд*
"""

_SCOPE = """
child* kid kids infant* teen* minor* детск* ребенок ребенк* детям детей подрост*/adult* grown_up* взросл*/senior* elderly пенсион* пожил*
beginner* basic* novice* начинающ* базов*/advanced* professional* продвинут* профессионал*
new fresh unseen unfamiliar learn* studying новы* незнаком* неизуч* изучени* учить выучить/old previous* familiar known review* revise* studied repeat* повтор* знаком* изученн* пройден* стар* повторени*
active_phase active_stage active_interval* work_period* work_for effort* working_phase active_part активн*_интервал* активн*_фаз* активн*_этап* нагрузк* работа_в_подход*/rest* break* recovery* resting resting_time отдых* перерыв* восстановлени* передышк*
full_color color colour colored coloured цветн* цвете полноцвет*/monochrome* black_and_white grayscale gray_scale black_ink greyscale черно_бел* черн*_краск* оттенк*_сер* без_цвет* монохром*
public publicly shared open_to_everyone публич* общедоступ* всем/private personal only_me приватн* личн* только_мне закрыт*
local* internal* onboard* локальн* внутренн* устройстве/cloud* external* remote* облак* облачн* внешн* удаленн*
single* individual* one_item one_file one_cell one_user one_contact one_device one_page только_од* один_файл одн*_ячейк*/entire* whole* everything all_files all_items all_cells all_users all_contacts all_devices all_pages весь всю целиком все_файл* все_элемент* все_ячейк*
current* selected* this_one on_screen текущ* выбранн* открытое_приглаш*/all_items every_item everyone all_users all_contacts all_devices all_pages все_сразу все_элемент* целиком все_пользовател* все_устройств* все_страниц*
finished completed done завершенн* готов* выполненн*/pending incomplete* unfinished outstanding незавершенн* ожидающ* невыполненн*
available* vacancy vacant in_stock free свободн* доступн* в_наличии/unavailable unavailable* occupied busy sold_out занят* недоступн* нет_в_наличии
"""

_OPERATIONS = """
fold folded folding folds tuck* inward* сложи* складыв* прижм* сверн* убери_зерк*/unfold* fold_out unfold_spread fold_*_out extend* outward* разлож* расклад* расправ* разверн* раскро*
accept* agree* confirm* approve* attend* yes join* take_part* going_to* приня* прими подтверж* подтвер* участв* соглас* одобр*/decline* reject* refuse* ignore* opt_out pass_on* negative_response turn_down* отклон* отказ* откаж* отверг* отрицательн*/tentative maybe undecided возможно под_вопросом
pause* suspend* break* temporarily* hold_on take_a_break перерыв* пауз* приостанов* временн*/resume* continue* unpause* carry_on возобнов* продолж*/end finish* stop* terminate* complete* заверш* закончи* останови* закончить
play hear воспроиз* проиграй*/identify recognize recognise determine find_out_what распозн* определи* узнай_что
calibrate* recalibrat* calibration* калибр* откалибр*/read_out heading* compass_direction direction азимут* направлен*
suggest* recommend* advise* hint* best_move подска* совет* посовет*/resign* concede* surrender* admit_defeat сдат* сдаюсь поражени* сдайся
resign* surrender* concede* сдат* сдайся поражени*/new_game start_a_game restart* new_match new_*_game нов*_парти* начать_игр* начни_игр*
reserve* request_a_hold place_a_hold on_hold place_*_hold book_a book_the book_tickets заказать заброни* брон* резервир*/cancel* return* refund* revoke* отмен* верни возврат* сдать_билет*
reserve* reservation* booking* book_a book_the book_tickets place_*_hold on_hold брон* заброни* зарезервир* отложи* заказать/available* availability* in_stock has_a_copy have_a_copy check_whether в_наличии доступн* наличи* свободн*_экземпляр* есть_в
buy* purchase* pay_for order_tickets купи* покуп* оплат* закажи_билет*/depart* departure_time timetable* schedule* leave_time отправлен* расписан*/statement* выписк* время_отбыт*
arriv* departure* leave_time отправлен* прибыт*/journey_time travel_time how_long duration* сколько_ехать продолжительн* длительность
cut_out trim* delete* remove* erase* crop* выреж* вырез* обреж* удали*/rewind* skip* jump* seek* перемот* прокрут* вперед* назад*
issue* send_message* send_a_message post_a_message invite_someone пригласи отправь_сообщ* пришли_сообщ*/permission* allow* deny* forbid* prevent* grant* разреш* запрет* прав[оа]
begin* start* launch* инициир* нача* начни запусти* запус*/postpone* delay* snooze* defer* отлож* отсроч* перенеси*
send* forward_to* делись отправ* перешл* пришли/share_with* поделись* опубликуй* публикуй*
copy* duplicate* clone* скопир* дублир*/move* shift* transfer* перенес* передвин* перемест*/rename* переимен*/delete* erase* discard* удали* сотри*
restore* recover* retrieve* undo* восстанов* верни* достань* отменить_удал*/empty* erase* discard* clear* permanently_delete* очист* удали* стереть* сотри* безвозврат*
pin pinned закреп* прикреп*/unpin* откреп* сними_закреп*
lock* block* заблокир* запри*/unlock* unblock* разблок* отопри*
upload* publish* выгрузи* опубликуй*/download* скач* загрузи_с*/sync* синхрон*
connect* join_network подключ*/disconnect* разъедин* отключиться* отсоедин*
install* установи_прилож* установи_пакет*/uninstall* remove_app* удали_прилож*
subscribe* follow* подпиш* подписат*/unsubscribe* unfollow* отпиш* отписат*
include* add* attach* insert* добав* включи_в* встав* вложи*/exclude* remove* detach* subtract* удали* убери* выч* исключи*
increase* raise* boost* turn_up* louder up_by* больше прибав* увелич* подним* громче выше/decrease* reduce* lower* turn_down* quieter down_by* меньше умень* убав* опусти* тише ниже
activate* enable* allow* grant* switch_on* turn_on* включ* разреш* активир*/deactivate* disable* prevent* disallow* deny* forbid* switch_off* turn_off* выключ* отключ* деактив* запрет*
send* outgoing transfer_to* отправ* исходящ* получател*/receive* incoming get_from* получи* входящ*
encode* encrypt* зашифр* кодир*/decode* decrypt* расшиф* декод*
compress* zip архивир* сожми* сжат*/extract* unzip* decompress* распак* извлек*
save* bookmark* store* запомни* сохра* заклад*/restore* load* retrieve* восстано* загрузи*
check_in log_in sign_in enter войти* зайти* вход_в*/check_out log_out sign_out выйти* выход_из*
reverse* invert* mirror_image* разверн* отраз*/rotate* spin* поверни* вращ*
calculate* compute* measure* perimeter area_of посчита* вычисл* площад* периметр*/draw* sketch* create* нарису* начерт* рису*
change* resize* modify* edit* измен* отредактир*/draw* sketch* нарису* начерт*
spell* say_aloud по_буквам произнес*/how_many count* посчита* скольк* подсчит*/rhyme* рифм*/stress* ударени*
route* directions* get_to navigate добрат* доехать* проехат* маршрут*/elevation height altitude sea_level высот* уровн*_мор*
forward_*_invitation* переслать_приглаш* перешли_приглаш*/decline* accept* отклон* приня*
open opens unlock_open открыть открой раскрой*/close closes закрыть закрой закро*
background* фон* задн*_план*/foreground* передн*_план*
left_channel левый_канал/right_channel правый_канал
radius_of* diameter* диаметр*/circumference* периметр*
bring_forward raise_layer* на_передн* наверх/send_backward* lower_layer* на_задн* назад*
start* begin* launch* запусти* начать начни/stop* end finish* quit закончи* прекрати* останови* заверш*
country* nation* nationality* стран* национальн*/syllable* spell* letter* слог* букв*
absolute_position* from_the_start second_mark minute_mark с_начала* с_самого_начала*/rewind* skip* вперед* назад*
total_session* entire_session* весь_сеанс* всю_тренировк*/between_exercises rest_period* между_упражн*
show_*_invite* show_*_invitation* покаж*_отклонен* кто_уже*/приня* отклон* accept* decline*
payment* amount* сколько* сумм*_последн*/recipient* whom who_did* кому получател*
"""


def _pattern(src):
    return re.compile(r"\b(?:"+"|".join(s.replace("_"," ").replace("*",r"\w*")
                                      for s in src.split())+r")\b")


def _families(src):
    return tuple(tuple(_pattern(s) for s in line.split("/")) for line in src.splitlines() if line)


FAMILIES = tuple(map(_families, (_MOTION, _DIMENSIONS, _CHANNELS, _SCOPE, _OPERATIONS)))
# Special cases: distinguish the requested setting from the environment or
# condition under which it is used. Each predicate can occur in either text.
# Paired indicators for action, scope and domain (query a, description b).
# 0-5   permission, permission query, advice, execution, undo, notification
# 6-11  time constraint, time unit, relative and absolute setters, part, side
# 12-17 equipment, heating, training, action phase, rest phase, alternate media
# 18-23 weather, identify, music, collection, purchase, list update
# 24-29 access command, direct command, exercise, camera, selected, entire
_ROLES = tuple(_pattern(line) for line in """
permission* allow* may grant* prevent* revoke* disable* enable* deny* forbid* let block* members regular_members* access прав[оа] разреш* запрет* доступ* участник* запрещ* позволь* пусть отключи* включи* возможность
is_*_allowed does_*_have_access what_permissions* у_кого_доступ разрешено_ли какие_права which_apps* what_apps* who_can who_is_allowed who_has_permission has_access is_allowed list_apps какие_прилож* как*_прилож* кто_может кому_разреш* у_кого_есть_доступ
suggest* recommend* advise* help_me_find should_i best_move hint* подска* совет* посовету* какой_ход лучше_сделать
do_*_for_me do_it_for_me play_the_move make_the_move make_a_move сделай_за_меня выполни_за_меня сходи_за_меня
cancel cancelled revoke postpone* delay_until* return_tickets* refund* отмен* отсроч* верни_билет*
alert* alarm* warn* notify* notification* wake* remind* разбуд* предупред* напом* уведом* будильник* оповещен*
for_just* for_only* only_for for_an_hour for_a_day for_a_minute for_one* только_на* всего_на* на_час на_минуту
seconds* minutes* hours* days* time_limit* секунд* минут* час* дней сутки суток время
increase* decrease* reduce* raise* turn_up* turn_down* прибав* убав* уменьш* увелич* сократи* опусти* подними*
set* configure* adjust* зада* установ* отрегул* настро*
only_the* just_the* first_step* last_step* one_side* driver_s_side passenger_s_side только_од* со_стороны* лишь_од* первый_шаг* последн*_шаг*
left_side right_side one_side* driver_s* passenger_s* selected_side* лев*_сторон* прав*_сторон* со_стороны* выбранн*_шаг* конкретн*_шаг*
mirror* heater* heating* cool* lights* lamp* подогрев* обогрев* нагрев* охлажд* освещен* свет*
heat* cool* warming* подогрев* обогрев* нагрев* охлажд*
work* training* exercise* workout* set* active_interval* отдых* трениров* упражн* подход* нагрузк* перерыв* активн*_интервал*
work_period* effort* exercise* active* work_in* of_work нагрузк* активн* упражн*
rest rest_period* rest_break* break* recovery* resting отдых* перерыв* восстановлен* передышк* пауз*
audiobook* ebook* electronic_copy electronic_version аудиокниг* электронн*_книг*
cloudy weather* snow* rain* windy* облач* погод* дожд* снег*
identify* recogn* name_that* who_sing* who_is_singing назов* как_назыв* кто_поет распозн* определ*
song* music* tune* artist* track* sing* песн* музык* исполнит* мелод* поет
album* альбом*
buy* purchase* pay_for* purchase* order_tickets* купи* оплат* покуп*
shopping_list grocery_list wishlist список_покупок* список_желаний
permission* allow* deny* grant* prevent* разреш* запрет* прав[оа] доступ*
send_a_message* post_a_message invite_*_to send_*_to* chat_message* сообщени* отправь_сообщ* пришли_ссыл* пригласи*
active_interval* rest_period* work_for* work_in* break_between* exercise* workout* training* active_phase* отдых* перерыв* нагрузк* трениров* упражн* активн*_фаз* активн*_интервал*
picture* camera* photo* shot* shutter* exposure* камер* сним* съем* кадр* фото* автоспуск*
single* selected* current* specific* this_* only_* one_item* один* одну одно выбранн* текущ* данн* только_один
everything whole* entire* all_items* all_files* all_types* целиком всех_вид* все_файлы* все_элементы* всю весь все_сразу
""".splitlines() if line)
_CANCEL = _pattern("never_mind nevermind not_now another_time actually_i_ll actually_i_will actually_i_remember no_let_s "
                   "changed_my_mind wait_no forget_it no_thanks scratch_that передумал* отбой "
                   "нет_продолж* нет_давай хотя_нет оставь_как забей не_надо отмени_это")
_RELATIVE = _pattern("by на")
_QUERY = _pattern("which_library* what_library* в_какой_библиотек* кто_получил* кто_может")
_EXACT = _pattern("on_sunday on_saturday on_monday on_tuesday on_wednesday on_thursday on_friday на_воскресень* на_субботу на_понедельник на_вторник на_среду на_четверг на_пятницу")
_PERIOD = _pattern("weekends* weekdays* будн* выходн*")
_RESUME = _pattern("resume* continue возобнов* продолжи")
_PAUSE = _pattern("pause* suspend* приостанов* пауз*")
_NUM = re.compile(r"\b(?:\d+|one|two|three|four|five|ten|один|два|три|четыре|пять|десять)\b")


def _signature(text, family):
    result={}
    for i,axis in enumerate(family):
        sides=frozenset(j for j,rx in enumerate(axis) if rx.search(text))
        if sides:
            result[i]=sides
    return result


@lru_cache(maxsize=16384)
def _extract(raw):
    text=" ".join(re.findall(r"\w+",raw.casefold().replace("ё","е")))
    text=re.sub(r"\b(?:melody of the ringtone|мелоди\w* звон\w*)\b","ringtone",text)
    text=re.sub(r"\b(?:won t be|will not attend|not attending|не смогу участвовать)\b","decline",text)
    text=re.sub(r"\b(?:remove the pin|take off the pin|stop keeping.{0,36}pinned|no longer pinned)\b","unpin",text)
    text=re.sub(r"\b(?:сними с паузы|после паузы|пауза закончилась)\b","возобновить",text)
    text=text.replace("дай отбой","отклонить").replace("не изученн","неизученн").replace("without color","monochrome")
    # Resolve separable verb particles before looking at their roots.
    text=re.sub(r"\bfold ((?:\w+ ){0,6})out\b",r"unfold \1",text)
    text=re.sub(r"\b(?:right now|сейчас же)\b","now",text)
    return (tuple(_signature(text,f) for f in FAMILIES), tuple(bool(r.search(text)) for r in _ROLES),
            bool(_CANCEL.search(text)), bool(_NUM.search(text)),bool(_RELATIVE.search(text)),
            bool(_QUERY.search(text)))


def _compare(q,d):
    both=q.keys() & d.keys()
    disjoint=sum(q[i].isdisjoint(d[i]) for i in both)
    partial=sum(not q[i].issubset(d[i]) for i in both)-disjoint
    return disjoint,len(both)-disjoint,partial,len(q)-len(both),len(d)-len(both)


def features(text,tool,lang):
    """First return value is the 0–4 penalty, all other channels are evidence."""
    fields=tool.get("parameters",{}).get("properties",{}).values()
    desc=" ".join([tool.get("description",""),*sorted(f.get("description","") for f in fields)])
    q,a,cancel,num,relative,inquiry=_extract(text)
    d,b,_,_,_,_=_extract(desc)
    groups=tuple(_compare(x,y) for x,y in zip(q,d))
    counts=[v for g in groups for v in g]
    switch=any(p.get("type")=="boolean" for p in fields)
    number=any(p.get("type") in ("integer","number") for p in fields)
    # Opposite intents are compatible in an on/off schema. In contrast,
    # asking who has a permission never constitutes a request to change it.
    flags=[
        cancel, a[1] and switch and b[24], a[3] and b[2],
        a[4] and not b[4] and not switch, a[5] and not b[5] and not a[24] and not (switch and a[0]), a[6] and not b[7],
        a[8] and b[9] and relative and num and not b[8],
        a[10] and not b[11], a[13] and not b[13] and not number,
        a[15] and not a[16] and b[16] and b[14],
        a[16] and not b[16] and b[15] and not b[27],
        a[17] and not b[17], a[18] and not b[18] and not b[27] and not switch and b[7],
        a[20] and a[21] and not b[21] and b[19],
        a[23] and not b[23], a[25] and switch and b[24] and not a[0],
        a[26] and b[27] and not a[27] and not b[26], a[27] and b[26] and not a[26] and not b[27],
        a[29] and not b[29] and b[28] and (switch or not number),
        inquiry and not b[1],
        bool(_RESUME.search(text.casefold()) and _PAUSE.search(" ".join(desc.casefold().split()[:2])) and not _PAUSE.search(text.casefold()) and not re.search(r"\b(hold|later|after|потом)\b",text.casefold())),
        bool(_EXACT.search(text.casefold()) and _PERIOD.search(desc.casefold())),
    ]
    n=sum(g[0] for g in groups)
    strong=sum(flags)
    cost=min(4.,max(2.4*bool(n),2.2*bool(strong),3.7*cancel)+.45*max(0,n+strong-1))
    return list(map(float,(cost,n,strong,*counts,*flags)))
