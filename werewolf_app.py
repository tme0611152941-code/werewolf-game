import streamlit as st
import random

st.set_page_config(page_title="Werewolf Room Game", page_icon="🐺", layout="centered")


def reset_night_actions():
    st.session_state.night_actions = {
        "wolf_target": None,
        "guard_target": None,
        "witch_save": False,
        "witch_poison": None,
    }


def init_game():
    defaults = {
        "phase": "setup",          # setup, role_reveal, night, morning, day_vote, hunter_revenge, gameover
        "round": 1,
        "players": [],             # list of dict: {name, pin, role, alive, cursed_turned}
        "setup_temp_players": [],  # เก็บรายชื่อ + รหัสก่อนเริ่มเกม
        "current_idx": 0,
        "unlocked": False,
        "night_actions": {
            "wolf_target": None,
            "guard_target": None,
            "witch_save": False,
            "witch_poison": None,
        },
        "last_guard_target": None,
        "witch_potions": {"heal": True, "poison": True},
        "seer_result": None,
        "morning_log": [],
        "pending_hunter": None,
        "next_phase_after_hunter": "day_vote",
        "winner": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def start_new_round_same_players(role_counts):
    """สุ่มบทบาทใหม่ให้รายชื่อและรหัสเดิม โดยไม่ล้างผู้เล่น"""
    base_players = [
        {"name": p["name"], "pin": p["pin"]}
        for p in (
            st.session_state.setup_temp_players
            if st.session_state.setup_temp_players
            else st.session_state.players
        )
    ]
    roles = (
        ["หมาป่า"] * role_counts["wolf"]
        + ["ผู้ต้องสาป"] * role_counts["cursed"]
        + ["หมอดู"] * role_counts["seer"]
        + ["บอดี้การ์ด"] * role_counts["guard"]
        + ["แม่มด"] * role_counts["witch"]
        + ["นายพราน"] * role_counts["hunter"]
        + ["ชาวบ้าน"] * role_counts["villager"]
    )
    random.shuffle(roles)

    st.session_state.players = [
        {
            "name": p["name"],
            "pin": p["pin"],
            "role": r,
            "alive": True,
            "cursed_turned": False,
        }
        for p, r in zip(base_players, roles)
    ]
    st.session_state.round = 1
    st.session_state.current_idx = 0
    st.session_state.unlocked = False
    st.session_state.last_guard_target = None
    st.session_state.witch_potions = {"heal": True, "poison": True}
    st.session_state.seer_result = None
    st.session_state.morning_log = []
    st.session_state.pending_hunter = None
    st.session_state.next_phase_after_hunter = "day_vote"
    st.session_state.winner = None
    reset_night_actions()
    st.session_state.phase = "role_reveal"


def reset_all_players():
    st.session_state.setup_temp_players = []
    st.session_state.players = []
    st.session_state.round = 1
    st.session_state.current_idx = 0
    st.session_state.unlocked = False
    st.session_state.last_guard_target = None
    st.session_state.witch_potions = {"heal": True, "poison": True}
    st.session_state.seer_result = None
    st.session_state.morning_log = []
    st.session_state.pending_hunter = None
    st.session_state.winner = None
    reset_night_actions()
    st.session_state.phase = "setup"


def check_win_condition():
    alive_players = [p for p in st.session_state.players if p["alive"]]
    wolves = [p for p in alive_players if p["role"] == "หมาป่า"]
    non_wolves = [p for p in alive_players if p["role"] != "หมาป่า"]

    if len(wolves) == 0:
        st.session_state.winner = "ฝ่ายชาวบ้าน (Village) 🎉"
        st.session_state.phase = "gameover"
        return True
    if len(wolves) >= len(non_wolves):
        st.session_state.winner = "ฝ่ายหมาป่า (Werewolf) 🐺"
        st.session_state.phase = "gameover"
        return True
    return False


def get_next_alive_idx(start_idx):
    players = st.session_state.players
    for i in range(start_idx, len(players)):
        if players[i]["alive"]:
            return i
    return None


def resolve_night():
    na = st.session_state.night_actions
    dead_tonight = []
    cursed_turned_names = []

    wolf_target = na["wolf_target"]
    guard_target = na["guard_target"]
    witch_save = na["witch_save"]
    witch_poison = na["witch_poison"]

    # ตรวจสอบการถูกหมาป่ากัด
    if wolf_target:
        protected = (wolf_target == guard_target) or witch_save
        if not protected:
            target_player = next(p for p in st.session_state.players if p["name"] == wolf_target)
            if target_player["role"] == "ผู้ต้องสาป" and not target_player["cursed_turned"]:
                # กลายร่างเป็นหมาป่าแทนการตาย
                target_player["role"] = "หมาป่า"
                target_player["cursed_turned"] = True
                cursed_turned_names.append(wolf_target)
            else:
                dead_tonight.append(wolf_target)

    # ตรวจสอบการถูกยาพิษแม่มด (มีผลแม้คนนั้นถูกหมาป่ากัดหรือบอดี้การ์ดกันไว้)
    if witch_poison and witch_poison not in dead_tonight:
        dead_tonight.append(witch_poison)

    st.session_state.last_guard_target = guard_target
    log = []
    hunter_died = None

    if cursed_turned_names:
        log.append("🌑 มีคำสาปเกิดขึ้นเมื่อคืน... **ผู้ต้องสาปถูกกัดและกลายร่างเป็นหมาป่าแล้ว!**")

    if not dead_tonight:
        log.append("🌙 เมื่อคืนนี้... **ไม่มีใครเสียชีวิต!**")
    else:
        for name in dead_tonight:
            for p in st.session_state.players:
                if p["name"] == name:
                    p["alive"] = False
                    log.append(f"💀 **{name}** ถูกพบเป็นศพในตอนเช้า")
                    if p["role"] == "นายพราน":
                        hunter_died = name

    st.session_state.morning_log = log
    st.session_state.pending_hunter = hunter_died
    st.session_state.next_phase_after_hunter = "day_vote"

    reset_night_actions()
    st.session_state.seer_result = None
    st.session_state.phase = "morning"


init_game()

st.title("🐺 Werewolf: ห้องลับหมาป่า")
if st.session_state.phase != "setup":
    st.caption(f"รอบที่ {st.session_state.round} | ระบบ Pass-and-Play (รหัส 1 ตัว)")

# ---------------------------------------------------------
# 1. SETUP
# ---------------------------------------------------------
if st.session_state.phase == "setup":
    st.subheader("1. เพิ่มผู้เล่นและตั้งรหัส 1 ตัว")
    st.info("แนะนำให้เล่น 5 คนขึ้นไป (มี หมาป่า, ผู้ต้องสาป, หมอดู, บอดี้การ์ด, แม่มด, นายพราน, ชาวบ้าน)")

    with st.form("add_player_form", clear_on_submit=True):
        col1, col2 = st.columns([3, 1])
        name = col1.text_input("ชื่อผู้เล่น")
        pin = col2.text_input("รหัส (1 ตัว)", type="password", max_chars=1)
        submitted = st.form_submit_button("➕ เพิ่มผู้เล่น")
        if submitted:
            if not name.strip() or len(pin) != 1:
                st.warning("กรุณาใส่ชื่อและรหัส 1 ตัวครับ")
            elif any(p["name"] == name.strip() for p in st.session_state.setup_temp_players):
                st.warning("มีชื่อนี้อยู่แล้ว กรุณาใช้ชื่ออื่น")
            else:
                st.session_state.setup_temp_players.append({"name": name.strip(), "pin": pin})

    if st.session_state.setup_temp_players:
        st.write(f"**รายชื่อผู้เล่น ({len(st.session_state.setup_temp_players)} คน):**")
        for idx, p in enumerate(st.session_state.setup_temp_players):
            c1, c2 = st.columns([4, 1])
            c1.write(f"{idx + 1}. {p['name']} (ล็อกรหัสแล้ว 🔒)")
            if c2.button("ลบ", key=f"del_{idx}"):
                st.session_state.setup_temp_players.pop(idx)
                st.rerun()

    st.divider()
    st.subheader("2. กำหนดจำนวนบทบาท")
    n = len(st.session_state.setup_temp_players)
    if n >= 4:
        col1, col2, col3 = st.columns(3)
        num_wolf = col1.number_input("🐺 หมาป่า", 1, max(1, n // 2), value=1 if n < 7 else 2)
        num_cursed = col2.number_input("🌑 ผู้ต้องสาป", 0, 1, value=1 if n >= 5 else 0)
        num_seer = col3.number_input("🔮 หมอดู", 0, 1, value=1)

        col4, col5, col6 = st.columns(3)
        num_guard = col4.number_input("🛡️ บอดี้การ์ด", 0, 1, value=1 if n >= 6 else 0)
        num_witch = col5.number_input("🧙‍♀️ แม่มด", 0, 1, value=1 if n >= 7 else 0)
        num_hunter = col6.number_input("🔫 นายพราน", 0, 1, value=1 if n >= 8 else 0)

        assigned = num_wolf + num_cursed + num_seer + num_guard + num_witch + num_hunter
        num_villager = n - assigned
        st.metric("👨‍🌾 ชาวบ้าน", num_villager)

        if num_villager < 0:
            st.error("จำนวนบทบาทพิเศษเกินจำนวนผู้เล่นครับ!")
        else:
            if st.button("🚀 เริ่มเกม & สุ่มบทบาท", type="primary", use_container_width=True):
                start_new_round_same_players(
                    {
                        "wolf": num_wolf,
                        "cursed": num_cursed,
                        "seer": num_seer,
                        "guard": num_guard,
                        "witch": num_witch,
                        "hunter": num_hunter,
                        "villager": num_villager,
                    }
                )
                st.rerun()
    else:
        st.caption("เพิ่มผู้เล่นอย่างน้อย 4 คนเพื่อเริ่มเกมครับ")

# ---------------------------------------------------------
# 2. ROLE REVEAL
# ---------------------------------------------------------
elif st.session_state.phase == "role_reveal":
    idx = st.session_state.current_idx
    player = st.session_state.players[idx]
    st.subheader(f"🔑 แจกบทบาทลับ ({idx + 1}/{len(st.session_state.players)})")
    st.info(f"ส่งเครื่องให้ **{player['name']}** เพื่อเข้าห้องดูบทบาทของตัวเอง")

    if not st.session_state.unlocked:
        pin_input = st.text_input("ใส่รหัส 1 ตัวเพื่อปลดล็อกห้อง", type="password", max_chars=1, key=f"rev_pin_{idx}")
        if st.button("ปลดล็อกห้อง", type="primary"):
            if pin_input == player["pin"]:
                st.session_state.unlocked = True
                st.rerun()
            else:
                st.error("รหัสไม่ถูกต้อง!")
    else:
        st.success(f"สวัสดี **{player['name']}**! บทบาทของคุณคือ:")
        st.markdown(f"<h1 style='text-align: center; color: #ff4b4b;'>{player['role']}</h1>", unsafe_allow_html=True)

        if player["role"] == "ผู้ต้องสาป":
            st.caption("หากคืนไหนคุณโดนหมาป่ากัด (และไม่ถูกปกป้อง/ชุบ) คุณจะไม่ตาย แต่จะกลายร่างเป็นหมาป่าแทน")
        elif player["role"] == "หมาป่า":
            other_wolves = [
                p["name"]
                for p in st.session_state.players
                if p["role"] == "หมาป่า" and p["name"] != player["name"]
            ]
            if other_wolves:
                st.warning(f"เพื่อนร่วมฝูงหมาป่าของคุณคือ: **{', '.join(other_wolves)}**")

        if st.button("🔒 รับทราบและล็อกห้อง", type="primary", use_container_width=True):
            st.session_state.unlocked = False
            if idx + 1 < len(st.session_state.players):
                st.session_state.current_idx += 1
            else:
                st.session_state.current_idx = get_next_alive_idx(0)
                st.session_state.phase = "night"
            st.rerun()

# ---------------------------------------------------------
# 3. NIGHT
# ---------------------------------------------------------
elif st.session_state.phase == "night":
    idx = st.session_state.current_idx
    player = st.session_state.players[idx]
    alive_names = [p["name"] for p in st.session_state.players if p["alive"]]
    alive_others = [n for n in alive_names if n != player["name"]]

    st.subheader(f"🌙 ช่วงกลางคืน (คืนที่ {st.session_state.round})")
    st.info(f"ถึงตาของ **{player['name']}** — กรุณาส่งเครื่องให้เจ้าตัว")

    if not st.session_state.unlocked:
        pin_input = st.text_input("ใส่รหัส 1 ตัวเพื่อเข้าห้องส่วนตัว", type="password", max_chars=1, key=f"night_pin_{idx}")
        if st.button("ปลดล็อกห้อง", type="primary"):
            if pin_input == player["pin"]:
                st.session_state.unlocked = True
                st.rerun()
            else:
                st.error("รหัสไม่ถูกต้อง!")
    else:
        role = player["role"]
        st.write(f"ห้องส่วนตัวของ: **{player['name']}** (บทบาท: **{role}**)")
        st.divider()
        action_done = False

        if role == "หมาป่า":
            other_wolves = [
                p["name"]
                for p in st.session_state.players
                if p["role"] == "หมาป่า" and p["name"] != player["name"] and p["alive"]
            ]
            if other_wolves:
                st.caption(f"เพื่อนหมาป่าที่ยังมีชีวิต: {', '.join(other_wolves)}")
            st.write("🐺 **ภารกิจหมาป่า:** เลือกเหยื่อที่จะกำจัดในคืนนี้")
            if st.session_state.night_actions["wolf_target"]:
                st.info(f"เพื่อนหมาป่าเลือก **{st.session_state.night_actions['wolf_target']}** ไว้แล้ว")
            target = st.selectbox("เลือกเป้าหมาย:", alive_others, key="wolf_sel")
            if st.button("ยืนยันการกัด & ล็อกห้อง", type="primary", use_container_width=True):
                st.session_state.night_actions["wolf_target"] = target
                action_done = True

        elif role == "หมอดู":
            st.write("🔮 **ภารกิจหมอดู:** เลือกผู้เล่น 1 คนเพื่อตรวจสอบ")
            if st.session_state.seer_result is None:
                target = st.selectbox("เลือกคนที่ต้องการส่อง:", alive_others, key="seer_sel")
                if st.button("ส่องบทบาท", type="primary"):
                    target_role = next(p["role"] for p in st.session_state.players if p["name"] == target)
                    # ผู้ต้องสาปที่ยังไม่กลายร่าง จะถูกตรวจว่าเป็นฝ่ายคนดี
                    is_wolf = "เป็น หมาป่า 🐺" if target_role == "หมาป่า" else "เป็น ฝ่ายคนดี 😇"
                    st.session_state.seer_result = f"ผลตรวจของ **{target}**: {is_wolf}"
                    st.rerun()
            else:
                st.success(st.session_state.seer_result)
                if st.button("🔒 รับทราบ & ล็อกห้อง", type="primary", use_container_width=True):
                    st.session_state.seer_result = None
                    action_done = True

        elif role == "บอดี้การ์ด":
            st.write("🛡️ **ภารกิจบอดี้การ์ด:** เลือกผู้เล่น 1 คนเพื่อปกป้อง (ห้ามซ้ำคนเดิม 2 คืนติด)")
            last_g = st.session_state.last_guard_target
            guard_choices = [n for n in alive_names if n != last_g]
            if last_g:
                st.caption(f"*คืนก่อนคุณปกป้อง {last_g} ไปแล้ว")
            target = st.selectbox("เลือกคนที่ต้องการปกป้อง:", guard_choices, key="guard_sel")
            if st.button("ยืนยันการปกป้อง & ล็อกห้อง", type="primary", use_container_width=True):
                st.session_state.night_actions["guard_target"] = target
                action_done = True

        elif role == "แม่มด":
            st.write("🧙‍♀️ **ภารกิจแม่มด:** ตัดสินใจใช้ยาวิเศษ")
            potions = st.session_state.witch_potions
            victim = st.session_state.night_actions["wolf_target"]
            use_heal = False
            poison_target = "ไม่ใช้ยาพิษ"

            if potions["heal"]:
                if victim:
                    st.warning(f"คืนนี้มีคนถูกหมาป่ากัดคือ: **{victim}**")
                    use_heal = st.checkbox(f"ใช้ยาชุบชีวิตช่วย {victim} (เหลือ 1 ขวด)")
                else:
                    st.info("คืนนี้ยังไม่มีใครถูกหมาป่ากัด")
            else:
                st.caption("ยาชุบชีวิต: ใช้หมดแล้ว")

            if potions["poison"]:
                poison_target = st.selectbox("ใช้ยาพิษกำจัดผู้เล่น (เหลือ 1 ขวด):", ["ไม่ใช้ยาพิษ"] + alive_others)
            else:
                st.caption("ยาพิษ: ใช้หมดแล้ว")

            if st.button("ยืนยันการตัดสินใจ & ล็อกห้อง", type="primary", use_container_width=True):
                if use_heal:
                    st.session_state.night_actions["witch_save"] = True
                    st.session_state.witch_potions["heal"] = False
                if poison_target != "ไม่ใช้ยาพิษ":
                    st.session_state.night_actions["witch_poison"] = poison_target
                    st.session_state.witch_potions["poison"] = False
                action_done = True

        else:
            st.write("😴 **ช่วงเวลานอนหลับ:** กดเลือกคนที่สงสัยไว้หลอกเพื่อน แล้วกดยืนยันครับ")
            st.selectbox("คนที่ฉันสงสัยคืนนี้:", alive_others, key=f"dummy_{idx}")
            if st.button("ยืนยันการนอนหลับ & ล็อกห้อง", type="primary", use_container_width=True):
                action_done = True

        if action_done:
            st.session_state.unlocked = False
            next_idx = get_next_alive_idx(idx + 1)
            if next_idx is not None:
                st.session_state.current_idx = next_idx
            else:
                resolve_night()
            st.rerun()

# ---------------------------------------------------------
# 4. MORNING
# ---------------------------------------------------------
elif st.session_state.phase == "morning":
    st.subheader(f"☀️ เช้าวันที่ {st.session_state.round}")
    for line in st.session_state.morning_log:
        st.markdown(f"### {line}")

    st.divider()
    if st.session_state.pending_hunter:
        st.error(f"🔫 **{st.session_state.pending_hunter}** คือ **นายพราน** และเสียชีวิตแล้ว!")
        if st.button("เข้าสู่หน้าให้นายพรานยิง", type="primary", use_container_width=True):
            st.session_state.phase = "hunter_revenge"
            st.rerun()
    else:
        if st.button("ดำเนินการต่อ (เช็กผล / เข้าสู่ช่วงโหวต)", type="primary", use_container_width=True):
            if not check_win_condition():
                st.session_state.phase = "day_vote"
            st.rerun()

# ---------------------------------------------------------
# 5. HUNTER REVENGE
# ---------------------------------------------------------
elif st.session_state.phase == "hunter_revenge":
    hunter_name = st.session_state.pending_hunter
    st.subheader("🔫 สกิลพิเศษ: นัดสุดท้ายของนายพราน")
    st.info(f"ส่งเครื่องให้ **{hunter_name}** เลือกคนที่จะยิงตามไปด้วย")

    alive_names = [p["name"] for p in st.session_state.players if p["alive"]]
    target = st.selectbox("เลือกคนที่ต้องการยิง:", alive_names)
    if st.button("💥 เหนี่ยวไก!", type="primary", use_container_width=True):
        for p in st.session_state.players:
            if p["name"] == target:
                p["alive"] = False
        st.session_state.pending_hunter = None
        if not check_win_condition():
            if st.session_state.next_phase_after_hunter == "night":
                st.session_state.round += 1
                st.session_state.current_idx = get_next_alive_idx(0)
                st.session_state.phase = "night"
            else:
                st.session_state.phase = "day_vote"
        st.rerun()

# ---------------------------------------------------------
# 6. DAY VOTE
# ---------------------------------------------------------
elif st.session_state.phase == "day_vote":
    st.subheader(f"🗣️ ช่วงกลางวัน (วันที่ {st.session_state.round}) — พูดคุย & โหวตประหาร")
    alive_names = [p["name"] for p in st.session_state.players if p["alive"]]
    st.write(f"**ผู้เล่นที่ยังมีชีวิตอยู่ ({len(alive_names)} คน):** {', '.join(alive_names)}")

    st.divider()
    vote_target = st.selectbox("เลือกผู้ที่ถูกโหวตประหารออกจากหมู่บ้าน:", ["ข้ามการโหวต (ไม่มีคนถูกประหาร)"] + alive_names)
    if st.button("⚖️ ยืนยันผลการโหวต", type="primary", use_container_width=True):
        hunter_voted = None
        if vote_target != "ข้ามการโหวต (ไม่มีคนถูกประหาร)":
            for p in st.session_state.players:
                if p["name"] == vote_target:
                    p["alive"] = False
                    if p["role"] == "นายพราน":
                        hunter_voted = vote_target

        if hunter_voted:
            st.session_state.pending_hunter = hunter_voted
            st.session_state.next_phase_after_hunter = "night"
            st.session_state.phase = "hunter_revenge"
        else:
            if not check_win_condition():
                st.session_state.round += 1
                st.session_state.current_idx = get_next_alive_idx(0)
                st.session_state.phase = "night"
        st.rerun()

# ---------------------------------------------------------
# 7. GAME OVER
# ---------------------------------------------------------
elif st.session_state.phase == "gameover":
    st.balloons()
    st.subheader("🏆 จบเกม!")
    st.success(f"ผู้ชนะคือ: **{st.session_state.winner}**")

    st.write("### 📜 เฉลยบทบาทผู้เล่นทั้งหมด")
    for p in st.session_state.players:
        status = "รอดชีวิต ✅" if p["alive"] else "เสียชีวิต 💀"
        turned_note = " (เคยเป็นผู้ต้องสาปแล้วกลายร่าง)" if p.get("cursed_turned") else ""
        st.write(f"- **{p['name']}**: {p['role']}{turned_note} ({status})")

    st.divider()
    n = len(st.session_state.players)
    st.write("### 🔁 เล่นต่อทันที (เก็บชื่อ + รหัสเดิม)")
    c1, c2, c3 = st.columns(3)
    num_wolf = c1.number_input("หมาป่า", 1, max(1, n // 2), value=1 if n < 7 else 2, key="rem_wolf")
    num_cursed = c2.number_input("ผู้ต้องสาป", 0, 1, value=1 if n >= 5 else 0, key="rem_cursed")
    num_seer = c3.number_input("หมอดู", 0, 1, value=1, key="rem_seer")

    c4, c5, c6 = st.columns(3)
    num_guard = c4.number_input("บอดี้การ์ด", 0, 1, value=1 if n >= 6 else 0, key="rem_guard")
    num_witch = c5.number_input("แม่มด", 0, 1, value=1 if n >= 7 else 0, key="rem_witch")
    num_hunter = c6.number_input("นายพราน", 0, 1, value=1 if n >= 8 else 0, key="rem_hunter")

    assigned = num_wolf + num_cursed + num_seer + num_guard + num_witch + num_hunter
    num_villager = n - assigned

    if num_villager < 0:
        st.error("จำนวนบทบาทพิเศษเกินจำนวนผู้เล่นครับ!")
    else:
        if st.button("⚡ สุ่มบทบาทใหม่ & เล่นต่อทันที", type="primary", use_container_width=True):
            start_new_round_same_players(
                {
                    "wolf": num_wolf,
                    "cursed": num_cursed,
                    "seer": num_seer,
                    "guard": num_guard,
                    "witch": num_witch,
                    "hunter": num_hunter,
                    "villager": num_villager,
                }
            )
            st.rerun()

    if st.button("🗑️ ล้างรายชื่อทั้งหมด (เริ่มใหม่หมด)", use_container_width=True):
        reset_all_players()
        st.rerun()
