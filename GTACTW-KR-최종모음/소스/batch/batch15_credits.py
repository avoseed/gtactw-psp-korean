# -*- coding: utf-8 -*-
import json, os, re
BASE=r"E:\claude session"
eu=json.load(open(os.path.join(BASE,"gxt_EU.json"),encoding="utf-8"))
tr=json.load(open(os.path.join(BASE,"translations.json"),encoding="utf-8"))

ROLE={
 "ART DIRECTOR":"아트 디렉터","TECHNICAL MANAGER":"기술 매니저","WRITTEN BY":"각본",
 "LEAD ARTIST":"리드 아티스트","LEAD CHARACTER ARTIST":"리드 캐릭터 아티스트",
 "TECHNICAL ARTISTS":"테크니컬 아티스트","ANIMATION":"애니메이션","GRAPHIC DESIGN":"그래픽 디자인",
 "ARTISTS":"아티스트","LEAD AUDIO ENGINEER":"리드 오디오 엔지니어","LEAD AUDIO PROGRAMMER":"리드 오디오 프로그래머",
 "LEAD PROGRAMMERS":"리드 프로그래머","NETWORK PROGRAMMERS":"네트워크 프로그래머","PROGRAMMERS":"프로그래머",
 "LEAD LEVEL DESIGNER":"리드 레벨 디자이너","SENIOR LEVEL DESIGNERS":"시니어 레벨 디자이너",
 "SENIOR MULTIPLAYER LEVEL DESIGNER":"시니어 멀티플레이어 레벨 디자이너","LEVEL DESIGNERS":"레벨 디자이너",
 "QA TEAM":"QA 팀","ASSOCIATE PRODUCER":"어소시에이트 프로듀서","PRODUCERS":"프로듀서","EXECUTIVE PRODUCER":"총괄 프로듀서",
 "Studio President":"스튜디오 대표","Studio Head":"스튜디오 총괄","Producer":"프로듀서","Art Director":"아트 디렉터",
 "Technical Manager":"기술 매니저","Written by":"각본","Lead Artist":"리드 아티스트","Lead Character Artist":"리드 캐릭터 아티스트",
 "Technical Artists":"테크니컬 아티스트","Animation":"애니메이션","Graphic Design":"그래픽 디자인","Graphic Designer":"그래픽 디자이너",
 "Artists":"아티스트","Lead Audio Engineer":"리드 오디오 엔지니어","Audio Engineer":"오디오 엔지니어",
 "Lead Audio Programmer":"리드 오디오 프로그래머","Lead Programmers":"리드 프로그래머","Network Programmers":"네트워크 프로그래머",
 "Programmers":"프로그래머","Lead Level Designer":"리드 레벨 디자이너","Senior Level Designers":"시니어 레벨 디자이너",
 "Senior Multiplayer Level Designer":"시니어 멀티플레이어 레벨 디자이너","Level Designers":"레벨 디자이너",
 "QA Manager":"QA 매니저","QA":"QA","IT":"IT","Admin Team":"관리 팀","Additional Support":"추가 지원",
 "Technical Directors":"테크니컬 디렉터","Assistant Producer":"어시스턴트 프로듀서","Soundtrack mastered by":"사운드트랙 마스터링",
 "Dialogue Editing":"대사 편집","Concept Artist":"콘셉트 아티스트","Writer":"작가","Development Assistant":"개발 어시스턴트",
 "Lead New Media Designer":"리드 뉴미디어 디자이너","Senior New Media Designer":"시니어 뉴미디어 디자이너",
 "New Media Designers":"뉴미디어 디자이너","Executive Producer":"총괄 프로듀서","VP of Creative":"크리에이티브 부사장",
 "VP of Product Development":"제품 개발 부사장","VP of Quality Assurance":"품질 관리 부사장","Senior Lead Analyst":"시니어 리드 분석가",
 "Project Lead":"프로젝트 리드","Test Team":"테스트 팀","Technical Analyst":"테크니컬 분석가",
 "Business Development Director":"사업 개발 이사","Soundtrack Supervisors":"사운드트랙 감독","Production Team":"프로덕션 팀",
 "Motion Graphics":"모션 그래픽","Research":"리서치","Rockstar Publishing Team":"락스타 퍼블리싱 팀","Cover Art":"커버 아트",
 "Deputy Quality Assurance Manager":"품질 관리 부매니저","Senior Q.A. Supervisors":"시니어 Q.A. 감독","Q.A. Supervisors":"Q.A. 감독",
 "Senior Lead Testers":"시니어 리드 테스터","Lead Testers":"리드 테스터","Game Testers":"게임 테스터",
 "Senior Localization Supervisor":"시니어 현지화 감독","Localization Supervisors":"현지화 감독",
 "Senior Localization Testers":"시니어 현지화 테스터","Localization Testers":"현지화 테스터","IT Supervisor":"IT 감독",
}
def dec(sym):
    o=[]
    for c in sym:
        if c==10:o.append("\n")
        elif c==0x20:o.append(" ")
        elif 0x21<=c<0x7f:o.append(chr(c))
        elif c>=0xff00:o.append("<%04x>"%c)
        else:o.append("<%04x>"%c)
    return "".join(o)
missing=set()
for ci in [63,64]:
    c=eu[ci]; strmap={}
    for i,s in enumerate(c["strings"]):
        t=dec(s)
        m=re.match(r"^<ff0c>(.+)$",t)
        if m:
            label=m.group(1).strip()
            if label in ROLE:
                strmap[str(i)]="<ff0c>"+ROLE[label]
            else:
                missing.add(label)
        # last string carries terminator <0000>? check
    # preserve terminator: last EU string ends with 0 -> our JP original already has it; we only override headers
    tr[str(ci)]=strmap
print("unmapped role labels:", sorted(missing))
json.dump(tr, open(os.path.join(BASE,"translations.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=0)
print("credits done. containers:", len(tr), "strings:", sum(len(v) for v in tr.values()))
