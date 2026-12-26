---
name: cinematic-sound-design
description: 为视频、宣传片、展厅、动效和纪录片做声音设计。按画面与旁白选择环境声、拟音、音乐和留白，给出逐帧声音方案，用获准的本地素材制作分轨与 A/B 试听。单纯转写或合成朗读另行处理。
---

# 视频声音设计 · V03

1. 先区分方案、试听与执行。保留镜号、帧率、切点、已锁对白和原工程。列各段信息焦点、听点与原声。文稿阶段标明时间暂定。
2. 在技能目录用 `python -B scripts/select_rules.py --scene 片头揭示 --brief`。列场景 `--list`，保护对白 `--voice`，禁止预告 `--surprise`，不用调性层 `--no-tonal`，锁定配乐 `--lock-music`。按需查 `--ids R13 R39 --sources`。冲突看[关系](relations/choices.md)，模糊感受看[感受](feelings/guide.md)，无 Python 看[索引](references/decisions.md)和[偏好](taste/confirmed.json)。
3. 按镜号交付起止、焦点、各轨保留与删减、落点、作用和撤回条件。先用原声，标明缺失素材或授权，无需每个切点都加声。区分[来源](references/sources.md)和推导。
4. 验证或混音才读[事件表](references/render.md)。同画面同基底，每段只改一项，分听效果与全混。未试听只报实测数据。按[复盘](reviews/review.md)处理反馈。当前要求优先。单次选择不记为长期偏好。
