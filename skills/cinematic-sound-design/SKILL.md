---
name: cinematic-sound-design
description: 为视频、宣传片、展厅、动效和纪录片做声音设计。按画面与旁白选择环境声、拟音、音乐和留白，给出逐帧声音方案，用获准的本地素材制作分轨与 A/B 试听。单纯转写或合成朗读另行处理。
---

# 视频声音设计 · V03

1. 明确交付是方案、试听还是执行。保留镜号、帧率、画面切点、已锁对白和原工程。先列各段唯一信息焦点、听点及现有声音。文稿阶段标明时间暂定。
2. 在技能目录运行 `python -B scripts/select_rules.py --scene 片头揭示 --brief`。换场景用 `--list`，有话语加 `--voice`，不能预告加 `--surprise`，不用调性层加 `--no-tonal`。只按需展开 `--ids R13 R39 --sources`。冲突看[关系](relations/choices.md)，模糊感受看[感受](feelings/guide.md)，无 Python 看[索引](references/decisions.md)和[偏好](taste/confirmed.json)。
3. 按镜号交付起止、焦点、各轨保留与删减、落点、作用和撤回条件。先让原声承担任务，列出素材与授权缺口，勿为每个切镜加声。区分[来源](references/sources.md)和推导。
4. 需要验证或混音才读[事件表](references/render.md)。同画面同基底，每段只改一项，分听效果与全混。未试听只报实测数据。按[复盘](reviews/review.md)处理反馈。当前要求优先于项目反馈和已确认偏好，一次选择不能自动变成长久标准。
