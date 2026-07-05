# -*- coding: utf-8 -*-
import json, os
BASE=r"E:\claude session"
tr=json.load(open(os.path.join(BASE,"translations.json"),encoding="utf-8"))
c=tr["163"]
# JP 163 has 86 strings: 0-75 aligned w/ EU, then 76-82 = EN category dupes, 83 = Basket,
# 84 = EU76 (can't place order), 85 = EU77 (AmmuNation deliver + terminator)
c["76"]="권총"
c["77"]="서브머신건"
c["78"]="산탄총"
c["79"]="돌격소총"
c["80"]="중화기"
c["81"]="투척물"
c["82"]="기타"
c["83"]="장바구니"
c["84"]="이전 주문을 수령하기 전엔 새 주문을 넣을 수 없습니다"
c["85"]="애뮤네이션넷은 총기를 문 앞까지 배달합니다.\\n<ff28>을 눌러 도움말을 더 보세요.<0000>"
# ensure no stale <0000> on 77 now that it's not last
if c["77"].endswith("<0000>"): c["77"]=c["77"][:-6]
json.dump(tr, open(os.path.join(BASE,"translations.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=0)
print("163 fixed. c163 len:", len(c), "keys max:", max(int(k) for k in c))
