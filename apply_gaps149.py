# -*- coding: utf-8 -*-
"""json149 미번역 갭 일괄 번역 적용(케이스별 판단). translations.json['149']에 채움.
UI=한글, 차량/레이스/미션=음역·의미번역, 음악가/유저/브랜드=영어유지, 포맷코드=원본유지(스킵).
백업 후 적용. 사용자가 translations.json 검토·수정 가능."""
import json, shutil
F=r'E:\claude session\translations.json'
tr=json.load(open(F,encoding='utf-8'))
j=tr['149']
# 영어원문 -> 한글 (내 판단). 키=영어(중복 자동적용).
EN_KO={
 # --- UI ---
 '<c>PAUSE':'<ff0c>일시정지','GO':'출발','START':'시작','On':'켬','Off':'끔',
 'Police':'경찰','Enforcer':'인포서','miles':'마일','Map Data Pending':'지도 데이터 로딩 중',
 '1st':'1위','2nd':'2위','st':'위','nd':'위','rd':'위','th':'위','RP':'RP',
 # --- 음악가/브랜드/유저: 영어유지 ---
 'Ammu-Nation':'Ammu-Nation','j_nutter08':'j_nutter08','Ticklah':'Ticklah','Deadmau5':'Deadmau5',
 'Alchemist':'Alchemist','Truth & Soul':'Truth & Soul','Prairie Cartel':'Prairie Cartel',
 'DJ Khalil':'DJ Khalil','Tortoise':'Tortoise','Turntables on the Hudson':'Turntables on the Hudson','Anvil':'Anvil',
 # --- 레이스명 (음역) ---
 'Varsity Vendetta':'바시티 벤데타','Terminal Velocity':'터미널 벨로시티','South Slopes Sprint':'사우스 슬로프 스프린트',
 'Colony Clash':'콜로니 클래시','Castle Cannonball':'캐슬 캐넌볼','Suffolk Streak':'서퍽 스트릭',
 'Fortside Flight':'포트사이드 플라이트','Outlook Outrun':'아웃룩 아웃런','Docks Dash':'독스 대시',
 'Charge Chase':'차지 체이스',"Schottler 'G' Shift":'쇼틀러 G 시프트','Firefly Fun Run':'파이어플라이 펀런',
 'Meadows Mash Up':'메도스 매시업','Junction Jaunt':'정션 조언트','Chinatown Charge':'차이나타운 차지',
 'BOABO Burn-up':'BOABO 번업','Eastern Equalizer':'이스턴 이퀄라이저','Northwood Flash':'노스우드 플래시',
 "Industrial 'Hammer' GT":'인더스트리얼 해머 GT','Burning Bridges':'버닝 브리지스','Schottler Sweep':'쇼틀러 스윕',
 'Dukes Dynamo':'듀크스 다이너모','Broker Open':'브로커 오픈','Algonquin Auto-trial':'알곤퀸 오토트라이얼',
 'Star Junction Circuit':'스타 정션 서킷','Middle Park Motivator':'미들파크 모티베이터','Bohan Classic':'보한 클래식','Bohan Rally':'보한 랠리',
 # --- 미션명 (음역/의미) ---
 'Under the Gun':'위기일발','Tricks of the Triad':'트라이어드의 계략','Natural Burn Killer':'내추럴 번 킬러',
 "Carpe 'Dime'":'카르페 다임','Recruitment Drive':'모집 작전','Kenny Strikes Back':'케니의 역습','Store Wars':'스토어 워즈',
 'Copter Carnage':'헬기 대참사','Pursuit Farce':'추격 소동','Payback':'보복','The Wheelman':'운전기사',
 'Missed the Boat?':'배를 놓쳤나?','Rat Race':'쥐떼 경주','Pimp His Ride':'차량 개조','Whack the Racers':'레이서 제거',
 "Jackin' Chan":'재킨 챈','Raw Deal':'날것의 거래','Trail Blazer':'트레일 블레이저','Sa-Boat-Age':'보트 사보타주',
 'The Offshore Offload':'앞바다 하역','Counterfeit Gangster':'가짜 갱스터','By Myriads of Swords':'무수한 검으로',
 'One Shot, One Kill':'원샷 원킬','Slaying With Fire':'화염의 학살','Clear the Pier':'부두 소탕',
 'Stealing the Show':'무대 강탈','Bomb Disposal':'폭탄 해체','Driven to Destruction':'파괴로의 질주',
 'Flatliner':'플랫라이너','Dragon Haul Z':'드래곤 홀 Z','The Fandom Menace':'팬텀 메너스','So Near, Yet Sonar':'가까이, 그러나 소나',
 'Cash & Burn':'캐시 앤 번','Hit from the Tong':'조직의 청부','The Tow Job':'견인 작전',
 'Weapons of Mass Distraction':'대량 교란 무기','The Tail Bagging the Dogs':'미행 소탕','Street of Rage':'분노의 거리',
 'Scrambled':'스크램블','Torpedo Run':'어뢰 발사','Evidence Dash':'증거 회수','Operation Northwood':'노스우드 작전',
 'Wi-Find':'와이파인드','Salt in the Wound':'상처에 소금','Grave Situation':'중대한 상황','Steal the Wheels':'차량 탈취',
 'Oversights':'실책',"The World's a Stooge":'세상은 꼭두각시','Double Trouble':'이중고',
 'Faster Pusher Man! Sell! Sell!':'더 빨리 팔아! 팔아!','See No Evil':'악을 보지 말라','Convoy Conflict':'호송 충돌',
 'A Shadow of Doubt':'의심의 그림자','Friend or Foe?':'아군인가 적인가?',"Arms Out of Harm's Way":'무기 회수',
 'The Wages of Hsin':'신의 대가','A Rude Awakening':'거친 각성','Deadly Xin':'치명적인 신','Xin of the Father':'아버지의 신',
 # --- 차량명 (음역/의미) ---
 'Admiral':'애드미럴','Blista':'블리스타','Dukes':'듀크스','Polmav':'폴마브','NOOSE Enforcer':'누스 인포서',
 'Buccaneer':'버커니어','Fire Truck':'소방차','Rhino':'라이노','Ambulance':'구급차','Burrito':'부리토',
 'Flatbed':'플랫베드','Speeder':'스피더','Angel':'엔젤','Cabbie':'캐비','Hellenbach':'헬렌바흐','Tanker':'탱커',
 'Banshee':'밴시','Comet':'코멧','Police Patrol':'경찰 순찰차','Yankee':'양키','Turismo':'투리스모',
 'Cognoscenti':'코노센티','Chavos':'차보스','Cavalcade':'카발케이드','Cavalcade FXT':'카발케이드 FXT','Bobcat':'밥캣',
 'Recovery':'레커차','Formula R':'포뮬러 R','Resolution X':'레절루션 X','MK GT9':'MK GT9','500 XLR8':'500 XLR8',
 'Style SR':'스타일 SR','Cityscape':'시티스케이프','Bulldozer':'불도저','FIB Rancher':'FIB 랜처','Reefer':'리퍼',
 'Coast Guard Dinghy':'해안경비 딩기','Coast Guard Launch':'해안경비 런치','Destroyer':'디스트로이어','Dinghy':'딩기',
 'Bus':'버스','Gumshoe':'검슈','Wet Ski':'제트스키','Cruiser':'크루저','Defender':'디펜더','Go Kart':'고카트',
 'Infernus':'인페르누스','Patriot':'패트리어트','Sabre GT':'세이버 GT','Stallion':'스탤리온','Sultan':'술탄',
 'Peyote':'페이오티','Ingot':'인곳','Perennial':'퍼레니얼','Hearse':'영구차','Limo':'리무진','Manana':'마냐나',
 'NRG 900':'NRG 900','Alphamail':'알파메일','Baggage Handler':'수하물 카트','Chopper':'헬기','Voodoo':'부두',
 'Sparrow':'스패로우','Zhouboat':'저우보트','Sanchez':'산체스','Jetmax':'제트맥스','Dragon Wagon':'드래곤 왜건',
}
# 스킵(포맷코드): 131,132,297 는 원본유지(빈칸 두면 빌드가 원본 보존)
import json as _j
EU=_j.load(open(r'E:\claude session\gxt_EU.json',encoding='utf-8'))
def dec_en(codes):
    s=''
    for c in codes:
        if c==0x0a: s+='\\n'
        elif 0x20<=c<0x7f: s+=chr(c)
        elif c>=0xff00: s+='<%x>'%(c&0xff)
        else: s+='{%d}'%c
    return s
applied=0; missing=[]
for jsi_str in list(j.keys())+[str(k) for k in range(1391)]:
    pass
# jsi -> english 로 매칭(149 컨테이너 전 인덱스 순회)
nstr_json=1391
for jsi in range(nstr_json):
    ko=j.get(str(jsi),'')
    if ko.strip(): continue
    try: en=dec_en(EU[149]['strings'][jsi])
    except Exception: continue
    if not any(ch.isalpha() for ch in en): continue
    if en in EN_KO:
        j[str(jsi)]=EN_KO[en]; applied+=1
    else:
        missing.append((jsi,en))
tr['149']=j
shutil.copy(F, F+'.bak_before_gaps149')
json.dump(tr, open(F,'w',encoding='utf-8'), ensure_ascii=False)
print('적용 %d개. 미처리(dict에 없음) %d개:'%(applied,len(missing)))
for jsi,en in missing[:30]: print('  [%d] %r'%(jsi,en))
