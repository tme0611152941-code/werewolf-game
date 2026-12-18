import streamlit as st
import random

# ตั้งค่าหน้าเว็บให้เหมาะกับหน้าจอ iPad
st.set_page_config(page_title="Werewolf Room Game", page_icon="🐺", layout="centered")

# ---------------------------------------------------------
# ฟังก์ชันเริ่มต้นสถานะเกม (Game State)
# ---------------------------------------------------------
def init_game():
    defaults = {
        "phase": "setup",          # setup, role_reveal, night, morning, day_vote, hunter_revenge, gameover
        "round": 1,
        "players": [],             # list of dict: {name, pin, role, alive}
        "setup_temp_players": [],  # เก็บรายชื่อก่อนเริ่มเกม
        "current_idx": 0,          # index ของผู้เล่นที่กำลังถึงตา
        "unlocked": False,         # สถานะปลดล็อกห้องด้วย PIN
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

def reset_game():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    init_game()

def check_win_condition():
    alive_players = [p for p in st.session_state.players if p["alive"]]
    wolves = [p for p in alive_players if p["role"] == "หมาป่า"]
    villagers = [p for p in alive_players if p["role"] != "หมาป่า"]

    if len(wolves) == 0:
        st.session_state.winner = "ฝ่ายชาวบ้าน (Village) 🎉"
        st.session_state.phase = "gameover"
        return True
    elif len(wolves) >= len(villagers):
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

    wolf_target = na["wolf_target"]
    guard_target = na["guard_target"]
    witch_save = na["witch_save"]
    witch_poison = na["witch_poison"]

    # ตรวจสอบการถูกหมาป่ากัด
    if wolf_target:
        if wolf_target == guard_target or witch_save:
            pass  # รอดชีวิตเพราะบอดี้การ์ดปกป้อง หรือแม่มดใช้ยาชุบ
        else:
            dead_tonight.append(wolf_target)

    # ตรวจสอบการถูกยาพิษแม่มด
    if witch_poison and witch_poison not in dead_tonight:
        dead_tonight.append(witch_poison)

    # อัปเดตสถานะผู้เล่นที่ตาย และจำคนล่าสุดที่บอดี้การ์ดปกป้อง
    st.session_state.last_guard_target = guard_target
    log = []
    hunter_died = None

    if not dead_tonight:
        log.append("🌙 เมื่อคืนนี้สงบสุขมาก... **ไม่มีใครเสียชีวิต!**")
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

    # รีเซ็ต action สำหรับคืนถัดไป
    st.session_state.night_actions = {
        "wolf_target": None,
        "guard_target": None,
        "witch_save": False,
        "witch_poison": None,
    }
    st.session_state.seer_result = None
    st.session_state.phase = "morning"

init_game()

# ---------------------------------------------------------
# ส่วนหัวของแอป
# ---------------------------------------------------------
st.title("🐺 Werewolf: ห้องลับหมาป่า")
if st.session_state.phase != "setup":
    st.caption(f"รอบที่ {st.session_state.round} | ระบบ Pass-and-Play (ล็อกห้องด้วย PIN)")

# ---------------------------------------------------------
# 1. PHASE: SETUP (เพิ่มผู้เล่นและตั้งรหัส PIN)
# ---------------------------------------------------------
if st.session_state.phase == "setup":
    st.subheader("1. เพิ่มผู้เล่นและตั้งรหัส PIN 4 หลัก")
    st.info("แนะนำให้เล่นอย่างน้อย 5 คนขึ้นไป (จะมี หมาป่า, หมอดู, บอดี้การ์ด, แม่มด, นายพราน, ชาวบ้าน)")

    with st.form("add_player_form", clear_on_submit=True):
        col1, col2 = st.columns([2, 1])
        name = col1.text_input("ชื่อผู้เล่น")
        pin = col2.text_input("รหัส PIN (4 หลัก)", type="password", max_chars=4)
        submitted = st.form_submit_button("➕ เพิ่มผู้เล่น")
        if submitted:
            if not name.strip() or len(pin) != 4:
                st.warning("กรุณาใส่ชื่อและรหัส PIN ให้ครบ 4 หลักครับ")
            elif any(p["name"] == name.strip() for p in st.session_state.setup_temp_players):
                st.warning("มีชื่อนี้อยู่แล้ว กรุณาใช้ชื่ออื่น")
            else:
                st.session_state.setup_temp_players.append({"name": name.strip(), "pin": pin})

    if st.session_state.setup_temp_players:
        st.write(f"**รายชื่อผู้เล่น ({len(st.session_state.setup_temp_players)} คน):**")
        for idx, p in enumerate(st.session_state.setup_temp_players):
            c1, c2 = st.columns([4, 1])
            c1.write(f"{idx+1}. {p['name']} (ล็อก PIN แล้ว 🔒)")
            if c2.button("ลบ", key=f"del_{idx}"):
                st.session_state.setup_temp_players.pop(idx)
                st.rerun()

    st.divider()
    st.subheader("2. กำหนดจำนวนบทบาท")
    n = len(st.session_state.setup_temp_players)
    if n >= 4:
        col1, col2, col3 = st.columns(3)
        num_wolf = col1.number_input("🐺 หมาป่า", 1, max(1, n // 2), value=1 if n < 7 else 2)
        num_seer = col2.number_input("🔮 หมอดู", 0, 1, value=1)
        num_guard = col3.number_input("🛡️ บอดี้การ์ด", 0, 1, value=1 if n >= 5 else 0)

        col4, col5, col6 = st.columns(3)
        num_witch = col4.number_input("🧙‍♀️ แม่มด", 0, 1, value=1 if n >= 6 else 0)
        num_hunter = col5.number_input("🔫 นายพราน", 0, 1, value=1 if n >= 7 else 0)
        assigned = num_wolf + num_seer + num_guard + num_witch + num_hunter
        num_villager = n - assigned
        col6.metric("👨‍🌾 ชาวบ้าน", num_villager)

        if num_villager < 0:
            st.error("จำนวนบทบาทพิเศษเกินจำนวนผู้เล่นครับ!")
        else:
            if st.button("🚀 เริ่มเกม & สุ่มบทบาท", type="primary", use_container_width=True):
                roles = (
                    ["หมาป่า"] * num_wolf
                    + ["หมอดู"] * num_seer
                    + ["บอดี้การ์ด"] * num_guard
                    + ["แม่มด"] * num_witch
                    + ["นายพราน"] * num_hunter
                    + ["ชาวบ้าน"] * num_villager
                )
                random.shuffle(roles)
                st.session_state.players = [
                    {"name": p["name"], "pin": p["pin"], "role": r, "alive": True}
                    for p, r in zip(st.session_state.setup_temp_players, roles)
                ]
                st.session_state.current_idx = 0
                st.session_state.unlocked = False
                st.session_state.phase = "role_reveal"
                st.rerun()
    else:
        st.caption("เพิ่มผู้เล่นอย่างน้อย 4 คนเพื่อเริ่มเกมครับ")

# ---------------------------------------------------------
# 2. PHASE: ROLE REVEAL (ผลัดกันดูบทบาทครั้งแรก)
# ---------------------------------------------------------
elif st.session_state.phase == "role_reveal":
    idx = st.session_state.current_idx
    player = st.session_state.players[idx]
    st.subheader(f"🔑 แจกบทบาทลับ ({idx+1}/{len(st.session_state.players)})")
    st.info(f"ส่งเครื่องให้ **{player['name']}** เพื่อเข้าห้องดูบทบาทของตัวเอง")

    if not st.session_state.unlocked:
        pin_input = st.text_input("ใส่รหัส PIN 4 หลักเพื่อปลดล็อกห้อง", type="password", max_chars=4, key=f"rev_pin_{idx}")
        if st.button("ปลดล็อกห้อง", type="primary"):
            if pin_input == player["pin"]:
                st.session_state.unlocked = True
                st.rerun()
            else:
                st.error("รหัส PIN ไม่ถูกต้อง!")
    else:
        st.success(f"สวัสดี **{player['name']}**! บทบาทของคุณคือ:")
        st.markdown(f"<h1 style='text-align: center; color: #ff4b4b;'>{player['role']}</h1>", unsafe_allow_html=True)

        # ถ้าเป็นหมาป่า ให้เห็นชื่อเพื่อนหมาป่าด้วยกัน
        if player["role"] == "หมาป่า":
            other_wolves = [p["name"] for p in st.session_state.players if p["role"] == "หมาป่า" and p["name"] != player["name"]]
            if other_wolves:
                st.warning(f"เพื่อนร่วมฝูงหมาป่าของคุณคือ: **{', '.join(other_wolves)}**")

        if st.button("🔒 รับทราบและล็อกห้อง", type="primary", use_container_width=True):
            st.session_state.unlocked = False
            if idx + 1 < len(st.session_state.players):
                st.session_state.current_idx += 1
            else:
                # ครบทุกคนแล้ว เข้าสู่คืนแรก
                st.session_state.current_idx = get_next_alive_idx(0)
                st.session_state.phase = "night"
            st.rerun()

# ---------------------------------------------------------
# 3. PHASE: NIGHT (วนทำภารกิจทีละคน)
# ---------------------------------------------------------
elif st.session_state.phase == "night":
    idx = st.session_state.current_idx
    player = st.session_state.players[idx]
    alive_names = [p["name"] for p in st.session_state.players if p["alive"]]
    alive_others = [n for n in alive_names if n != player["name"]]

    st.subheader(f"🌙 ช่วงกลางคืน (คืนที่ {st.session_state.round})")
    st.info(f"ถึงตาของ **{player['name']}** — กรุณาส่งเครื่องให้เจ้าตัว")

    if not st.session_state.unlocked:
        pin_input = st.text_input("ใส่รหัส PIN 4 หลักเพื่อเข้าห้องส่วนตัว", type="password", max_chars=4, key=f"night_pin_{idx}")
        if st.button("ปลดล็อกห้อง", type="primary"):
            if pin_input == player["pin"]:
                st.session_state.unlocked = True
                st.rerun()
            else:
                st.error("รหัส PIN ไม่ถูกต้อง!")
    else:
        role = player["role"]
        st.write(f"ห้องส่วนตัวของ: **{player['name']}** (บทบาท: **{role}**)")
        st.divider()

        action_done = False

        # --- บทบาท: หมาป่า ---
        if role == "หมาป่า":
            st.write("🐺 **ภารกิจหมาป่า:** เลือกเหยื่อที่จะกำจัดในคืนนี้")
            if st.session_state.night_actions["wolf_target"]:
                st.info(f"เพื่อนหมาป่าได้เลือก **{st.session_state.night_actions['wolf_target']}** ไว้แล้ว คุณสามารถกดยืนยันตามเดิมหรือเปลี่ยนเป้าหมายได้")
            target = st.selectbox("เลือกเป้าหมาย:", alive_others, key="wolf_sel")
            if st.button("ยืนยันการกัด & ล็อกห้อง", type="primary", use_container_width=True):
                st.session_state.night_actions["wolf_target"] = target
                action_done = True

        # --- บทบาท: หมอดู ---
        elif role == "หมอดู":
            st.write("🔮 **ภารกิจหมอดู:** เลือกผู้เล่น 1 คนเพื่อตรวจสอบว่าเป็นหมาป่าหรือไม่")
            if st.session_state.seer_result is None:
                target = st.selectbox("เลือกคนที่ต้องการส่อง:", alive_others, key="seer_sel")
                if st.button("ส่องบทบาท", type="primary"):
                    target_role = next(p["role"] for p in st.session_state.players if p["name"] == target)
                    is_wolf = "เป็น หมาป่า 🐺" if target_role == "หมาป่า" else "เป็น ฝ่ายคนดี 😇"
                    st.session_state.seer_result = f"ผลตรวจของ **{target}**: {is_wolf}"
                    st.rerun()
            else:
                st.success(st.session_state.seer_result)
                if st.button("🔒 รับทราบ & ล็อกห้อง", type="primary", use_container_width=True):
                    st.session_state.seer_result = None
                    action_done = True

        # --- บทบาท: บอดี้การ์ด ---
        elif role == "บอดี้การ์ด":
            st.write("🛡️ **ภารกิจบอดี้การ์ด:** เลือกผู้เล่น 1 คนเพื่อปกป้องคืนนี้ (ห้ามซ้ำคนเดิม 2 คืนติด)")
            last_g = st.session_state.last_guard_target
            guard_choices = [n for n in alive_names if n != last_g]
            if last_g:
                st.caption(f"*คืนก่อนคุณปกป้อง {last_g} ไปแล้ว คืนนี้จึงเลือกซ้ำไม่ได้")
            target = st.selectbox("เลือกคนที่ต้องการปกป้อง:", guard_choices, key="guard_sel")
            if st.button("ยืนยันการปกป้อง & ล็อกห้อง", type="primary", use_container_width=True):
                st.session_state.night_actions["guard_target"] = target
                action_done = True

        # --- บทบาท: แม่มด ---
        elif role == "แม่มด":
            st.write("🧙‍♀️ **ภารกิจแม่มด:** ตัดสินใจใช้ยาวิเศษของคุณ")
            potions = st.session_state.witch_potions
            victim = st.session_state.night_actions["wolf_target"]

            use_heal = False
            poison_target = "ไม่ใช้ยาพิษ"

            if potions["heal"]:
                if victim:
                    st.warning(f"คืนนี้มีคนถูกหมาป่ากัดคือ: **{victim}**")
                    use_heal = st.checkbox(f"ใช้ยาชุบชีวิตช่วย {victim} (เหลือ 1 ขวด)")
                else:
                    st.info("คืนนี้ยังไม่มีใครถูกหมาป่ากัด (หรือหมาป่ายังไม่ถึงตา)")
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

        # --- บทบาท: นายพราน / ชาวบ้าน (มีปุ่มหลอกให้เลือกชื่อเพื่อไม่ให้โป๊ะ) ---
        else:
            st.write("😴 **ช่วงเวลานอนหลับ:** เพื่อไม่ให้เพื่อนจับได้ว่าเป็นบทบาทธรรมดา ลองกดเลือกชื่อคนที่คุณสงสัยที่สุดไว้เล่นๆ แล้วกดยืนยันครับ (ไม่มีผลกับเกม)")
            st.selectbox("คนที่ฉันสงสัยคืนนี้:", alive_others, key=f"dummy_{idx}")
            if st.button("ยืนยันการนอนหลับ & ล็อกห้อง", type="primary", use_container_width=True):
                action_done = True

        # เปลี่ยนไปผู้เล่นคนถัดไป หรือคำนวณผลเมื่อครบทุกคน
        if action_done:
            st.session_state.unlocked = False
            next_idx = get_next_alive_idx(idx + 1)
            if next_idx is not None:
                st.session_state.current_idx = next_idx
            else:
                resolve_night()
            st.rerun()

# ---------------------------------------------------------
# 4. PHASE: MORNING (สรุปผลเมื่อคืน)
# ---------------------------------------------------------
elif st.session_state.phase == "morning":
    st.subheader(f"☀️ เช้าวันที่ {st.session_state.round}")
    for line in st.session_state.morning_log:
        st.markdown(f"### {line}")

    st.divider()
    if st.session_state.pending_hunter:
        st.error(f"🔫 **{st.session_state.pending_hunter}** คือ **นายพราน** และเสียชีวิตแล้ว! สามารถเลือกยิงลากผู้เล่น 1 คนไปตายด้วยได้")
        if st.button("เข้าสู่หน้าให้นายพรานยิง", type="primary", use_container_width=True):
            st.session_state.phase = "hunter_revenge"
            st.rerun()
    else:
        if st.button("ดำเนินการต่อ (เช็กผล / เข้าสู่ช่วงโหวต)", type="primary", use_container_width=True):
            if not check_win_condition():
                st.session_state.phase = "day_vote"
            st.rerun()

# ---------------------------------------------------------
# 5. PHASE: HUNTER REVENGE (นายพรานยิงก่อนตาย)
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
# 6. PHASE: DAY VOTE (คุยกันข้างนอกแล้วมากดโหวตประหาร)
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
# 7. PHASE: GAME OVER (สรุปผู้ชนะและเฉลยบทบาททั้งหมด)
# ---------------------------------------------------------
elif st.session_state.phase == "gameover":
    st.balloons()
    st.subheader("🏆 จบเกม!")
    st.success(f"ผู้ชนะคือ: **{st.session_state.winner}**")

    st.write("### 📜 เฉลยบทบาทผู้เล่นทั้งหมด")
    for p in st.session_state.players:
        status = "รอดชีวิต ✅" if p["alive"] else "เสียชีวิต 💀"
        st.write(f"- **{p['name']}**: {p['role']} ({status})")

    if st.button("🔄 เล่นใหม่อีกรอบ", type="primary", use_container_width=True):
        reset_game()
        st.rerun()
