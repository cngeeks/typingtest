"""English 与中文词库。拼音用数字标调，轻声为 5。"""

from __future__ import annotations

import random
import re
from typing import NamedTuple


class Word(NamedTuple):
    text: str
    hint: str = ""


_SYLLABLE = re.compile(r"[a-zü]+[1-5]\Z")


def _english(blob: str) -> tuple[Word, ...]:
    seen: set[str] = set()
    words: list[Word] = []
    for raw in blob.split():
        text = raw.strip().lower()
        if len(text) < 2 or not text.isalpha() or text in seen:
            continue
        seen.add(text)
        words.append(Word(text, ""))
    return tuple(words)


def _chinese(pairs: list[tuple[str, str]]) -> tuple[Word, ...]:
    seen: set[str] = set()
    words: list[Word] = []
    for text, hint in pairs:
        if text in seen:
            raise ValueError(f"重复词: {text}")
        seen.add(text)
        if len(text) < 2:
            raise ValueError(f"词太短: {text}")
        for ch in text:
            if not 0x4E00 <= ord(ch) <= 0x9FFF:
                raise ValueError(f"非汉字: {text}")
        parts = hint.split()
        if len(parts) != len(text):
            raise ValueError(f"拼音音节数不匹配: {text} / {hint}")
        for part in parts:
            if _SYLLABLE.fullmatch(part) is None:
                raise ValueError(f"拼音格式不对: {text} / {part}")
        words.append(Word(text, hint))
    return tuple(words)


EN_WORDS = _english(
    """
    the of and to in is you that it he was for on are with as his they be at
    one have this from or had by word but not what all were we when your can
    said there use an each which she do how their if will up other about out
    many then them these so some her would make like him into time has look
    two more write go see number no way could people my than first water been
    call who oil its now find long down day did get come made may part over
    new sound take only little work know place year live me back give most
    very after thing our just name good sentence man think say great where
    help through much before line right too mean old any same tell boy follow
    came want show also around form three small set put end does another well
    large must big even such because turn here why ask went men read need land
    different home us move try kind hand picture again change off play spell
    air away animal house point page letter mother answer found study still
    learn should world high every near add food between own below country
    plant last school father keep tree never start city earth eye light
    thought head under story saw left few while along might close something
    seem next hard open example begin life always those both paper together
    got group often run important until children side feet car mile night
    walk white sea began grow took river four carry state once book hear stop
    without second later miss idea enough eat face watch far real almost let
    above girl sometimes mountain cut young talk soon list song being leave
    family body music color stand sun question fish area mark dog horse bird
    problem complete room knew since ever piece told usually friend easy heard
    order red door sure become top ship across today during short better best
    however low hours black product happened whole measure remember early wave
    reached listen wind rock space covered fast several hold himself toward
    five step morning passed true hundred against pattern numeral table north
    slowly money map farm pulled draw voice seen cold cried plan notice south
    sing war ground fall king town unit figure certain field travel wood fire
    upon done road half ten fly gave box finally wait correct quickly person
    became shown minutes strong verb stars front feel fact inches street
    decided contain course surface produce building ocean class note nothing
    rest carefully scientist inside wheel stay green known island week less
    machine base ago stood plane system behind ran round boat game force
    brought understand warm common bring explain dry though language shape
    deep thousands yes clear equation yet government filled heat full hot
    check object rule among noun power cannot able six size dark ball material
    special heavy fine pair circle include built matter square perhaps bill
    felt suddenly test direction center farmer ready anything divided general
    energy subject moon region return believe dance member picked simple cell
    paint mind love cause rain exercise egg train blue wish drop developed
    window difference distance heart site sum summer wall forest probably legs
    sat main winter wide written length reason kept interest arms brother race
    present beautiful store job edge past sign record finished discovered wild
    happy beside gone sky glass million west lay weather root instrument meet
    third month paragraph raised represent soft whether clothes flower shall
    teacher held describe drive cross speak solve appear metal son either ice
    sleep village factor result jumped snow ride care floor hill pushed baby
    buy century outside everything tall already instead phrase soil bed copy
    free hope spring case laughed nation quite type themselves temperature
    bright lead everyone method section lake iron within dictionary hair age
    amount scale pound although per broken moment tiny possible gold milk
    quiet natural lot stone act build middle speed count someone sail rolled
    bear wonder smiled angle fraction killed melody bottom trip hole poor
    fight surprise french died beat exactly remain finger row least catch
    climbed wrote shouted continued itself else plain gas england burning
    design joined foot law ears grass grew skin valley cents key president
    brown trouble cool cloud lost sent symbol wear bad save experiment engine
    alone drawing east pay single touch information express mouth yard equal
    decimal yourself control practice report straight rise statement stick
    party seeds suppose woman coast bank period wire choose clean visit bit
    whose received garden please strange caught fell team captain direct ring
    serve child desert increase history cost maybe business separate uncle
    hunting flow lady student human art feeling supply corner electric insect
    crop tone hit sand doctor provide thus cook bone modern compound mine fit
    addition belong safe soldier guess silent trade rather compare crowd poem
    enjoy element indicate except expect flat seven interesting sense string
    blow famous value wing movement pole exciting branch thick blood sit chief
    stream planet rhythm eight science major observe tube necessary weight
    meat lifted process army hat property particular swim term current park
    sell shoulder industry wash block spread cattle sharp company radio action
    capital factory settled yellow southern truck fair printed ahead chance
    born level triangle molecule repeated column western church sister oxygen
    plural various agreed opposite wrong chart prepared pretty solution fresh
    shop suffix especially shoe actually nose afraid dead sugar adjective
    office huge gun similar death score forward stretched experience rose
    allow fear worker greek bought led march northern create difficult match
    win steel total deal determine evening keyboard accuracy character program
    network computer sentence language practice finger quick brown story movie
    health memory future friend answer problem solution family service market
    product development education question example together without another
    between something different important because however system picture
    travel simple mountain river morning weather
    """
)


ZH_WORDS = _chinese(
    [
        ("时间", "shi2 jian1"),
        ("工作", "gong1 zuo4"),
        ("中国", "zhong1 guo2"),
        ("可以", "ke3 yi3"),
        ("我们", "wo3 men5"),
        ("自己", "zi4 ji3"),
        ("发展", "fa1 zhan3"),
        ("社会", "she4 hui4"),
        ("问题", "wen4 ti2"),
        ("经济", "jing1 ji4"),
        ("国家", "guo2 jia1"),
        ("进行", "jin4 xing2"),
        ("什么", "shen2 me5"),
        ("这个", "zhe4 ge5"),
        ("就是", "jiu4 shi4"),
        ("不是", "bu2 shi4"),
        ("因为", "yin1 wei4"),
        ("所以", "suo3 yi3"),
        ("如果", "ru2 guo3"),
        ("但是", "dan4 shi4"),
        ("已经", "yi3 jing1"),
        ("还是", "hai2 shi4"),
        ("可能", "ke3 neng2"),
        ("需要", "xu1 yao4"),
        ("通过", "tong1 guo4"),
        ("目前", "mu4 qian2"),
        ("今天", "jin1 tian1"),
        ("明天", "ming2 tian1"),
        ("生活", "sheng1 huo2"),
        ("学习", "xue2 xi2"),
        ("朋友", "peng2 you3"),
        ("公司", "gong1 si1"),
        ("市场", "shi4 chang3"),
        ("技术", "ji4 shu4"),
        ("系统", "xi4 tong3"),
        ("网络", "wang3 luo4"),
        ("电脑", "dian4 nao3"),
        ("手机", "shou3 ji1"),
        ("游戏", "you2 xi4"),
        ("音乐", "yin1 yue4"),
        ("电影", "dian4 ying3"),
        ("故事", "gu4 shi4"),
        ("历史", "li4 shi3"),
        ("文化", "wen2 hua4"),
        ("教育", "jiao4 yu4"),
        ("科学", "ke1 xue2"),
        ("环境", "huan2 jing4"),
        ("城市", "cheng2 shi4"),
        ("家庭", "jia1 ting2"),
        ("孩子", "hai2 zi5"),
        ("父母", "fu4 mu3"),
        ("老师", "lao3 shi1"),
        ("学生", "xue2 sheng1"),
        ("学校", "xue2 xiao4"),
        ("大学", "da4 xue2"),
        ("课程", "ke4 cheng2"),
        ("考试", "kao3 shi4"),
        ("成绩", "cheng2 ji4"),
        ("努力", "nu3 li4"),
        ("成功", "cheng2 gong1"),
        ("失败", "shi1 bai4"),
        ("机会", "ji1 hui4"),
        ("挑战", "tiao3 zhan4"),
        ("未来", "wei4 lai2"),
        ("过去", "guo4 qu4"),
        ("现在", "xian4 zai4"),
        ("世界", "shi4 jie4"),
        ("和平", "he2 ping2"),
        ("安全", "an1 quan2"),
        ("健康", "jian4 kang1"),
        ("快乐", "kuai4 le4"),
        ("幸福", "xing4 fu2"),
        ("希望", "xi1 wang4"),
        ("梦想", "meng4 xiang3"),
        ("目标", "mu4 biao1"),
        ("计划", "ji4 hua4"),
        ("开始", "kai1 shi3"),
        ("结束", "jie2 shu4"),
        ("继续", "ji4 xu4"),
        ("完成", "wan2 cheng2"),
        ("帮助", "bang1 zhu4"),
        ("支持", "zhi1 chi2"),
        ("感谢", "gan3 xie4"),
        ("欢迎", "huan1 ying2"),
        ("知道", "zhi1 dao5"),
        ("觉得", "jue2 de5"),
        ("认为", "ren4 wei2"),
        ("喜欢", "xi3 huan1"),
        ("重要", "zhong4 yao4"),
        ("应该", "ying1 gai1"),
        ("必须", "bi4 xu1"),
        ("一直", "yi4 zhi2"),
        ("一起", "yi4 qi3"),
        ("一定", "yi2 ding4"),
        ("一样", "yi2 yang4"),
        ("一下", "yi2 xia4"),
        ("地方", "di4 fang5"),
        ("时候", "shi2 hou5"),
        ("东西", "dong1 xi5"),
        ("事情", "shi4 qing2"),
        ("方法", "fang1 fa3"),
        ("过程", "guo4 cheng2"),
        ("结果", "jie2 guo3"),
        ("原因", "yuan2 yin1"),
        ("条件", "tiao2 jian4"),
        ("能力", "neng2 li4"),
        ("水平", "shui3 ping2"),
        ("质量", "zhi4 liang4"),
        ("速度", "su4 du4"),
        ("方向", "fang1 xiang4"),
        ("内容", "nei4 rong2"),
        ("形式", "xing2 shi4"),
        ("情况", "qing2 kuang4"),
        ("信息", "xin4 xi1"),
        ("数据", "shu4 ju4"),
        ("服务", "fu2 wu4"),
        ("产品", "chan3 pin3"),
        ("价格", "jia4 ge2"),
        ("价值", "jia4 zhi2"),
        ("经验", "jing1 yan4"),
        ("研究", "yan2 jiu1"),
        ("发现", "fa1 xian4"),
        ("改变", "gai3 bian4"),
        ("提高", "ti2 gao1"),
        ("增加", "zeng1 jia1"),
        ("减少", "jian3 shao3"),
        ("保持", "bao3 chi2"),
        ("保护", "bao3 hu4"),
        ("选择", "xuan3 ze2"),
        ("决定", "jue2 ding4"),
        ("准备", "zhun3 bei4"),
        ("参加", "can1 jia1"),
        ("使用", "shi3 yong4"),
        ("了解", "liao3 jie3"),
        ("理解", "li3 jie3"),
        ("表达", "biao3 da2"),
        ("交流", "jiao1 liu2"),
        ("讨论", "tao3 lun4"),
        ("同意", "tong2 yi4"),
        ("反对", "fan3 dui4"),
        ("美丽", "mei3 li4"),
        ("干净", "gan1 jing4"),
        ("安静", "an1 jing4"),
        ("热闹", "re4 nao5"),
        ("方便", "fang1 bian4"),
        ("简单", "jian3 dan1"),
        ("复杂", "fu4 za2"),
        ("特别", "te4 bie2"),
        ("一般", "yi4 ban1"),
        ("当然", "dang1 ran2"),
        ("早上", "zao3 shang5"),
        ("晚上", "wan3 shang5"),
        ("上午", "shang4 wu3"),
        ("下午", "xia4 wu3"),
        ("昨天", "zuo2 tian1"),
        ("今年", "jin1 nian2"),
        ("去年", "qu4 nian2"),
        ("春天", "chun1 tian1"),
        ("夏天", "xia4 tian1"),
        ("秋天", "qiu1 tian1"),
        ("冬天", "dong1 tian1"),
        ("天气", "tian1 qi4"),
        ("阳光", "yang2 guang1"),
        ("雨水", "yu3 shui3"),
        ("风景", "feng1 jing3"),
        ("北京", "bei3 jing1"),
        ("上海", "shang4 hai3"),
        ("公园", "gong1 yuan2"),
        ("医院", "yi1 yuan4"),
        ("书店", "shu1 dian4"),
        ("咖啡", "ka1 fei1"),
        ("苹果", "ping2 guo3"),
        ("面包", "mian4 bao1"),
        ("米饭", "mi3 fan4"),
        ("蔬菜", "shu1 cai4"),
        ("水果", "shui3 guo3"),
        ("跑步", "pao3 bu4"),
        ("游泳", "you2 yong3"),
        ("阅读", "yue4 du2"),
        ("写作", "xie3 zuo4"),
        ("打字", "da3 zi4"),
        ("练习", "lian4 xi2"),
        ("休息", "xiu1 xi5"),
        ("睡觉", "shui4 jiao4"),
        ("旅行", "lü3 xing2"),
        ("照片", "zhao4 pian4"),
        ("声音", "sheng1 yin1"),
        ("颜色", "yan2 se4"),
        ("心情", "xin1 qing2"),
        ("感觉", "gan3 jue2"),
        ("思想", "si1 xiang3"),
        ("语言", "yu3 yan2"),
        ("文字", "wen2 zi4"),
        ("句子", "ju4 zi5"),
        ("文章", "wen2 zhang1"),
        ("新闻", "xin1 wen2"),
        ("报纸", "bao4 zhi3"),
        ("杂志", "za2 zhi4"),
        ("汽车", "qi4 che1"),
        ("火车", "huo3 che1"),
        ("飞机", "fei1 ji1"),
        ("地铁", "di4 tie3"),
        ("道路", "dao4 lu4"),
        ("桥梁", "qiao2 liang2"),
        ("建筑", "jian4 zhu4"),
        ("房间", "fang2 jian1"),
        ("厨房", "chu2 fang2"),
        ("窗户", "chuang1 hu5"),
        ("认真", "ren4 zhen1"),
        ("仔细", "zi3 xi4"),
        ("清楚", "qing1 chu5"),
        ("明白", "ming2 bai5"),
        ("容易", "rong2 yi4"),
        ("困难", "kun4 nan5"),
        ("危险", "wei1 xian3"),
        ("正确", "zheng4 que4"),
        ("错误", "cuo4 wu4"),
        ("完全", "wan2 quan2"),
        ("经常", "jing1 chang2"),
        ("有时", "you3 shi2"),
        ("总是", "zong3 shi4"),
        ("从来", "cong2 lai2"),
        ("马上", "ma3 shang4"),
        ("终于", "zhong1 yu2"),
        ("突然", "tu1 ran2"),
        ("慢慢", "man4 man4"),
        ("赶快", "gan3 kuai4"),
        ("为什么", "wei4 shen2 me5"),
        ("怎么样", "zen3 me5 yang4"),
        ("计算机", "ji4 suan4 ji1"),
        ("互联网", "hu4 lian2 wang3"),
        ("程序员", "cheng2 xu4 yuan2"),
        ("图书馆", "tu2 shu1 guan3"),
        ("键盘", "jian4 pan2"),
        ("屏幕", "ping2 mu4"),
        ("软件", "ruan3 jian4"),
        ("硬件", "ying4 jian4"),
        ("程序", "cheng2 xu4"),
        ("没有", "mei2 you3"),
        ("谢谢", "xie4 xie5"),
        ("再见", "zai4 jian4"),
        ("请问", "qing3 wen4"),
        ("早上好", "zao3 shang5 hao3"),
        ("打电话", "da3 dian4 hua4"),
        ("感兴趣", "gan3 xing4 qu4"),
        ("绿色", "lü4 se4"),
        ("女儿", "nü3 er2"),
        ("银行", "yin2 hang2"),
        ("得到", "de2 dao4"),
        ("成为", "cheng2 wei2"),
        ("关系", "guan1 xi4"),
        ("影响", "ying3 xiang3"),
        ("作用", "zuo4 yong4"),
        ("活动", "huo2 dong4"),
        ("会议", "hui4 yi4"),
        ("报告", "bao4 gao4"),
        ("项目", "xiang4 mu4"),
        ("任务", "ren4 wu5"),
        ("负责", "fu4 ze2"),
        ("管理", "guan3 li3"),
        ("设计", "she4 ji4"),
        ("实现", "shi2 xian4"),
        ("测试", "ce4 shi4"),
        ("功能", "gong1 neng2"),
        ("界面", "jie4 mian4"),
        ("窗口", "chuang1 kou3"),
        ("文件", "wen2 jian4"),
        ("文件夹", "wen2 jian4 jia1"),
        ("密码", "mi4 ma3"),
        ("账号", "zhang4 hao4"),
        ("邮件", "you2 jian4"),
        ("消息", "xiao1 xi5"),
        ("通知", "tong1 zhi1"),
        ("日历", "ri4 li4"),
        ("时钟", "shi2 zhong1"),
        ("分钟", "fen1 zhong1"),
        ("小时", "xiao3 shi2"),
        ("星期", "xing1 qi1"),
        ("周末", "zhou1 mo4"),
        ("假期", "jia4 qi1"),
        ("节日", "jie2 ri4"),
        ("礼物", "li3 wu4"),
        ("生日", "sheng1 ri4"),
        ("年龄", "nian2 ling2"),
        ("身体", "shen1 ti3"),
        ("眼睛", "yan3 jing1"),
        ("耳朵", "er3 duo5"),
        ("嘴巴", "zui3 ba5"),
        ("手指", "shou3 zhi3"),
        ("走路", "zou3 lu4"),
        ("吃饭", "chi1 fan4"),
        ("喝水", "he1 shui3"),
        ("喝茶", "he1 cha2"),
        ("牛奶", "niu2 nai3"),
        ("鸡蛋", "ji1 dan4"),
        ("面条", "mian4 tiao2"),
        ("味道", "wei4 dao4"),
        ("好看", "hao3 kan4"),
        ("好听", "hao3 ting1"),
        ("好玩", "hao3 wan2"),
        ("好吃", "hao3 chi1"),
        ("可爱", "ke3 ai4"),
        ("聪明", "cong1 ming5"),
        ("勇敢", "yong3 gan3"),
        ("诚实", "cheng2 shi2"),
        ("热情", "re4 qing2"),
        ("耐心", "nai4 xin1"),
        ("信心", "xin4 xin1"),
        ("注意", "zhu4 yi4"),
        ("关心", "guan1 xin1"),
        ("照顾", "zhao4 gu4"),
        ("忘记", "wang4 ji4"),
        ("记得", "ji4 de5"),
        ("想起", "xiang3 qi3"),
        ("告诉", "gao4 su5"),
        ("回答", "hui2 da2"),
        ("提问", "ti2 wen4"),
        ("解释", "jie3 shi4"),
        ("说明", "shuo1 ming2"),
        ("介绍", "jie4 shao4"),
        ("认识", "ren4 shi5"),
        ("见面", "jian4 mian4"),
        ("离开", "li2 kai1"),
        ("到达", "dao4 da2"),
        ("回来", "hui2 lai2"),
        ("进去", "jin4 qu4"),
        ("出来", "chu1 lai2"),
        ("上去", "shang4 qu4"),
        ("下来", "xia4 lai2"),
        ("旁边", "pang2 bian1"),
        ("中间", "zhong1 jian1"),
        ("左边", "zuo3 bian1"),
        ("右边", "you4 bian1"),
        ("前面", "qian2 mian4"),
        ("后面", "hou4 mian4"),
        ("上面", "shang4 mian4"),
        ("下面", "xia4 mian4"),
    ]
)


def generate_words(
    language: str,
    count: int,
    rng: random.Random,
    recent: list[str] | None = None,
) -> list[Word]:
    """抽词。recent 会被就地更新，用来避开刚出现过的词。"""
    pool = EN_WORDS if language == "en" else ZH_WORDS
    if language not in ("en", "zh"):
        raise ValueError(language)
    if recent is None:
        recent = []
    if count <= 0:
        return []
    picked: list[Word] = []
    guard = 0
    while len(picked) < count:
        word = pool[rng.randrange(len(pool))]
        guard += 1
        if word.text in recent and guard < 50:
            continue
        guard = 0
        picked.append(word)
        recent.append(word.text)
        if len(recent) > 40:
            del recent[0]
    return picked
