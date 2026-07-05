# -*- coding: utf-8 -*-
import json, os
BASE=r"E:\claude session"
eu=json.load(open(os.path.join(BASE,"gxt_EU.json"),encoding="utf-8"))
tr=json.load(open(os.path.join(BASE,"translations.json"),encoding="utf-8"))
def dec(sym):
    o=[]
    for c in sym:
        if c==10:o.append("\n")
        elif c==0x20:o.append(" ")
        elif 0x21<=c<0x7f:o.append(chr(c))
        elif c>=0xff00:o.append("<%04x>"%c)
        else:o.append("<%04x>"%c)
    return "".join(o)

OVR={
 "0":"<fef1>어이 친구. 뭘 찾아?",
 "1":"<fef1>요! 무슨 일이야?",
 "2":"<fef1>뭐가 필요해, 브라더?",
 "3":"<fef1>난 사고팔아, 임마. 찾는 거 있어?",
 "4":"<fef1>난 언제나 영업 중이야, 친구.",
 "5":"<fef1>어이 친구. 딱 맞춰 왔어...",
 "6":"<fef1>요! 감탄할 준비 해...",
 "7":"<fef1>너한테 딱인 거래가 있어, 브라더...",
 "8":"<fef1>임마, 내가 내놓는 거 들어보면 놀랄걸...",
 "9":"<fef1>내 말 들어봐. 이보다 좋은 거래 못 찾아, 친구.",
 "22":"<fef1>유로 없으면, 달러도 받아.",
 "62":"<fef1>이보다 싼 데는 어디서도 못 찾아, 친구.",
 "10":"<fef1>마음에 들어?",
 "11":"<fef1>자! 이 가격은 죽여준다니까.",
 "12":"<fef1>하루 종일 고르지 마. 무슨 말인지 알지?",
 "13":"<fef1>너 경찰이면 안 된다.",
 "15":"<fef1><feff> 좋아하지. 그거 다시 유행이야, 베이비. 대박으로!",
 "16":"<fef1><feff> 한 봉지에 딱 $<fefe>야. 있을 때 사둬.",
 "24":"<fef1>좋아. 얼마나 필요해?",
 "25":"<fef1>헤! <feff> 훔친 거라, 나한텐 다 이익이야, 브라더.",
 "26":"<fef1>자, 그게 내가 말하던 거야.",
 "27":"<fef1>친구, 거래 성립!",
 "28":"<fef1>네 스타일 마음에 들어, 친구.",
 "30":"<fef1>뭐 있어, 친구?",
 "35":"<fef1>내 여자들이 <feff> 필요해, 임마, <feff>! 왜 <feff> 하나도 없어? ...젠장!",
 "40":"<fef1><feff> 보면 기분 좋아져. 임마, 그게 지금 내 쇼핑 목록에 있어.",
 "41":"<fef1>오, 그래, <feff>! 딱 내가 찾던 거야. 한 봉지 $<fefe> 줄게.",
 "46":"<fef1>고급 <feff>이네, 친구.",
 "48":"<fef1><feff> 하고 해본 적 있어? ...진정해! 그냥 질문이야, 수작 아니고.",
 "53":"<fef1>너랑 거래해서 즐거웠어.",
 "54":"<fef1>좋아! <feff> 판 죄로 체포한다! ...아냐! 그냥 장난친 거야, 친구. 헤! 헤!",
 "55":"<fef1>언제든 다시 와.",
 "56":"<fef1>기억해, 난 연중무휴 24시간 영업이야, 베이비.",
 "57":"<fef1>내 재고는 늘 바뀌니까, 언제든 다시 와.",
 "58":"<fef1>벌써 가? 그래, 또 보자.",
 "59":"<fef1>또 보자고, 임마!",
 "60":"<fef1>어이! 부탁 하나 하자. 다음에 내 시간 낭비하고 싶으면 그냥 꺼져버려!",
 "61":"<fef1>아마추어!",
 "63":"<fef1>시간낭비꾼이랑 노닥거릴 시간 없어. 임마, 여기서 꺼져!",
 "64":"<fef1>대체 왜 내 시간 낭비하는 거야? 엿먹어, 임마!",
 "65":"<fef1>어이, 구경하는 건 상관없는데, 제발 좀! 뭐라도 사라고!",
 "71":"<fef1>어이! 살 형편도 안 되면 건들지 마.",
 "75":"<fef1>잘했어, 천재! 이런 거 아주 잘하네! 헤! 헤!",
 "76":"<fef1>임마, 너랑은 이런 거래 하루 종일도 하겠어!",
 "80":"<fef1>좋은 거래 했어, 친구.",
 "81":"<fef1>내 관대함을 알아주길 바라.",
 "90":"<fef1>뭐? ...방금 날 거덜 냈잖아. 남은 거 없어.",
 "91":"<fef1>임마, 어지간히 급한가 보네. 자, 거기서 코 좀 빼.",
 "95":"<fef1>스스로 꽤 만족스럽지, 응?",
 "96":"<fef1>알았어! 알았다고! 대박 쳤네. 약 올리지 마.",
 "97":"<fef1>지금 아주 우쭐하겠어, 응?",
 "98":"<fef1>그 재미 좀 나눠줄 수도 있었잖아, 친구.",
 "99":"<fef1>감탄했어. 방금 아주 훌륭한 수익 냈군.",
}
strmap={}
copied=0
for i in range(len(eu[80]["strings"])):
    si=str(i)
    if si in OVR:
        strmap[si]=OVR[si]
    else:
        # identical to 79? copy
        if dec(eu[80]["strings"][i])==dec(eu[79]["strings"][i]) and si in tr["79"]:
            strmap[si]=tr["79"][si]; copied+=1
        else:
            print("!! UNHANDLED 80[%d]: %s"%(i, dec(eu[80]["strings"][i])[:70]))
# terminator: EU last string has <0000>; our copies from 79 last differ. Ensure last carries <0000>.
last=str(len(eu[80]["strings"])-1)
if not strmap[last].endswith("<0000>"): strmap[last]+="<0000>"
tr["80"]=strmap
json.dump(tr, open(os.path.join(BASE,"translations.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=0)
print("batch20 done. copied from 79:",copied," overrides:",len(OVR)," containers:", len(tr), "strings:", sum(len(v) for v in tr.values()))
