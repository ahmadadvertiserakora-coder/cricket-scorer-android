import os, json, copy, uuid, textwrap
from datetime import datetime
from kivy.app import App
from kivy.metrics import dp
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner
from kivy.uix.widget import Widget
from kivy.uix.image import Image

# PDF export uses a small built-in PDF writer (no external ReportLab download needed).
def write_professional_scorecard_pdf(path, match, innings):
    """Write a clean, multi-page A4 cricket scorecard using only stdlib."""
    pages = []
    commands = []
    y = 790

    def esc(value):
        return str(value).encode("latin-1", "replace").decode("latin-1").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    def raw(cmd):
        commands.append(cmd)

    def text_at(x, yy, value, size=9, bold=False, color=(0.12, 0.16, 0.20)):
        r, g, b = color
        raw(f"{r:.3f} {g:.3f} {b:.3f} rg")
        raw(f"BT /{'F2' if bold else 'F1'} {size} Tf {x} {yy} Td ({esc(value)}) Tj ET")

    def line(x1, yy, x2, color=(0.78, 0.82, 0.86), width=0.7):
        r, g, b = color
        raw(f"{r:.3f} {g:.3f} {b:.3f} RG {width} w {x1} {yy} m {x2} {yy} l S")

    def new_page():
        nonlocal commands, y
        if commands:
            pages.append(commands)
        commands = []
        y = 790
        # top banner
        raw("0.055 0.12 0.18 rg 0 748 595 94 re f")
        text_at(38, 808, "CRICKET SCORER", 20, True, (1, 1, 1))
        text_at(38, 783, "OFFICIAL MATCH SCORECARD", 9, True, (0.35, 0.82, 0.90))
        y = 728

    def ensure(height=28):
        nonlocal y
        if y-height < 48:
            new_page()

    def section(title):
        nonlocal y
        ensure(32)
        # Draw the band wholly below the previous row baseline to avoid covering text.
        raw("0.91 0.95 0.97 rg 32 " + str(y-7) + " 531 15 re f")
        text_at(40, y-3, title.upper(), 9, True, (0.05, 0.28, 0.40))
        y -= 27

    def row(value, size=8, bold=False, indent=40):
        nonlocal y
        wrapped = textwrap.wrap(str(value), width=100) or [""]
        for part in wrapped:
            ensure(18)
            text_at(indent, y, part, size, bold)
            y -= 13

    def table_header(labels, xs):
        nonlocal y
        ensure(24)
        for label, x in zip(labels, xs):
            text_at(x, y, label, 8, True, (0.05, 0.28, 0.40))
        line(40, y-5, 555)
        y -= 17

    def table_data(values, xs, size=8):
        nonlocal y
        ensure(19)
        for value, x in zip(values, xs):
            text_at(x, y, str(value), size, False)
        y -= 14

    new_page()
    teams = match.get("teams", ["Team A", "Team B"])
    row("LIVE TIME: " + datetime.now().strftime("%I:%M:%S %p"), 9, True)
    row("DATE: " + str(match.get("match_date", "")) + "     GROUND: " + str(match.get("ground", "")) + "     TYPE: " + str(match.get("league_type", "")))
    row("MATCH: " + " vs ".join(teams), 11, True)
    row("SESSION: " + str(match.get("session", match.get("match_session", ""))))
    row("RESULT: " + str(match.get("result", "In progress")), 10, True)
    y -= 5
    line(32, y, 563, (0.12, 0.55, 0.68), 1.4)
    y -= 22

    for idx, inn in enumerate(innings):
        team = teams[idx] if idx < len(teams) else f"Team {idx+1}"
        section(f"Innings {idx+1} - {team}")
        overs = f"{inn.get('balls',0)//6}.{inn.get('balls',0)%6}"
        row(f"TOTAL  {inn.get('runs',0)}/{inn.get('wickets',0)}     OVERS  {overs}     RUN RATE  {(inn.get('runs',0)*6/inn.get('balls',1)):.2f}", 10, True)
        section("Batting")
        bat_x = [40, 245, 292, 335, 378, 425]
        table_header(["BATSMAN", "R", "B", "4s", "6s", "STATUS"], bat_x)
        for name, st in inn.get("bats", {}).items():
            status = st.get("dismissal") if st.get("out") else "Not out"
            table_data([str(name)[:27], st.get("runs",0), st.get("balls",0),
                        st.get("fours",0), st.get("sixes",0), str(status)[:22]], bat_x)
        extras = inn.get("extras", {})
        row("EXTRAS: " + "   ".join(f"{k} {v}" for k, v in extras.items()) + f"     TOTAL EXTRAS: {sum(extras.values())}", 8, True)
        section("Bowling")
        bowl_x = [40, 245, 292, 335, 378, 425]
        table_header(["BOWLER", "O", "M", "R", "W", "DOTS"], bowl_x)
        for name, st in inn.get("bowls", {}).items():
            table_data([str(name)[:27], f"{st.get('balls',0)//6}.{st.get('balls',0)%6}",
                        st.get("maidens",0), st.get("runs",0), st.get("wickets",0), st.get("dots",0)], bowl_x)
        section("Partnerships")
        partnership_rows = list(inn.get("partnerships", []))
        active_partnership = inn.get("partnership", {})
        active_pair = active_partnership.get("batters", [])
        if len(active_pair) == 2 and (active_partnership.get("runs", 0) or active_partnership.get("balls", 0)):
            partnership_rows.append(active_partnership)
        if partnership_rows:
            for part in partnership_rows:
                label = "CURRENT" if part is active_partnership else "COMPLETED"
                row(f"{label}: {' & '.join(part.get('batters', []))}: {part.get('runs',0)} runs ({part.get('balls',0)} balls)")
        else:
            row("No partnership runs recorded yet.")
        section("Over-by-over")
        has_over_details = bool(inn.get("over_details"))
        for over in inn.get("over_details", []):
            row(f"Over {over.get('over','')}  |  {over.get('bowler','')}  |  {' '.join(over.get('balls',[]))}  |  {over.get('runs',0)} runs")
        partial = inn.get("current_over", [])
        if partial:
            has_over_details = True
            row(f"Over {inn.get('balls',0)//6+1} (IN PROGRESS)  |  {inn.get('bowler') or 'Bowler'}  |  {' '.join(partial)}  |  {inn.get('over_charged',0)} runs so far")
        if not has_over_details:
            row("No deliveries recorded yet.")
        y -= 8

    ensure(35)
    line(32, y, 563, (0.12, 0.55, 0.68), 1.2)
    y -= 18
    text_at(40, y, "Generated by Cricket Scorer", 8, False, (0.40, 0.45, 0.50))
    pages.append(commands)

    objects = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        4: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
    }
    page_ids = []
    next_id = 5
    for page_cmds in pages:
        page_id, content_id = next_id, next_id + 1
        next_id += 2
        page_ids.append(page_id)
        stream = "\n".join(page_cmds).encode("latin-1", "replace")
        objects[page_id] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content_id} 0 R >>"
        ).encode("ascii")
        objects[content_id] = (
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream + b"\nendstream"
        )
    objects[2] = (
        "<< /Type /Pages /Kids [" + " ".join(f"{pid} 0 R" for pid in page_ids)
        + f"] /Count {len(page_ids)} >>"
    ).encode("ascii")
    max_id = max(objects)
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0] * (max_id + 1)
    for oid in range(1, max_id + 1):
        offsets[oid] = len(out)
        out.extend(f"{oid} 0 obj\n".encode("ascii"))
        out.extend(objects[oid] + b"\nendobj\n")
    xref = len(out)
    out.extend(f"xref\n0 {max_id+1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for oid in range(1, max_id + 1):
        out.extend(f"{offsets[oid]:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer\n<< /Size {max_id+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode("ascii")
    )
    with open(path, "wb") as f:
        f.write(out)

BG = (0.06, 0.10, 0.14, 1)
PANEL = (0.11, 0.17, 0.22, 1)
GREEN = (0.03, 0.48, 0.37, 1)
BLUE = (0.12, 0.34, 0.53, 1)
GOLD = (0.96, 0.78, 0.25, 1)
WHITE = (0.95, 0.97, 0.99, 1)

class CricketScorerAndroid(App):
    title = "Cricket Scorer"

    def build(self):
        Window.clearcolor = BG
        self.icon = os.path.join(os.path.dirname(__file__), "cricket_logo.png")
        self.match = None
        self.data = None
        self.undo_stack = []
        self.autosave = os.path.join(self.user_data_dir, "cricket_autosave.json")
        self.history_file = os.path.join(self.user_data_dir, "cricket_match_history.json")
        self.root_box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        self.home()
        return self.root_box

    def label(self, text, size=15, color=WHITE, height=None):
        w = Label(text=str(text), size_hint_y=None if height else 1,
                  height=dp(height) if height else None, font_size=dp(size),
                  color=color, halign="center", valign="middle")
        w.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0]-dp(8), None)))
        return w

    def btn(self, text, callback, color=BLUE, height=48):
        b = Button(text=text, size_hint_y=None, height=dp(height), font_size=dp(15),
                   bold=True, background_normal="", background_color=color,
                   color=WHITE)
        b.bind(on_release=lambda *_: callback())
        return b

    def field(self, hint, value=""):
        # Disable Kivy's implicit focus chain. Android IMEs can otherwise move
        # focus twice and make the previous field appear to receive new text.
        w = TextInput(hint_text=hint, text=str(value), multiline=False,
                      size_hint_y=None, height=dp(48), font_size=dp(16),
                      padding=(dp(10), dp(12)), background_color=PANEL,
                      foreground_color=WHITE, cursor_color=GOLD,
                      input_type="text", write_tab=False)
        w.focus_next = None
        w.focus_previous = None
        return w

    def reset(self):
        if getattr(self, "_live_clock_event", None):
            self._live_clock_event.cancel()
            self._live_clock_event = None
        self.root_box.clear_widgets()

    def scroll_page(self):
        sc = ScrollView(do_scroll_x=False)
        body = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))
        sc.add_widget(body)
        self.root_box.add_widget(sc)
        return body

    def header(self, body, title="CRICKET SCORER"):
        # Keep the cricket logo only as the Android launcher icon.
        # Do not display a logo image inside the app screens.
        body.add_widget(self.label(title, 24, GOLD, 42))

    def home(self):
        self.reset()
        body = self.scroll_page()
        self.header(body)
        body.add_widget(self.label("Professional Offline Cricket Scoring", 14, WHITE, 30))
        self.team1 = self.field("Team 1 name", "Team A")
        self.team2 = self.field("Team 2 name", "Team B")
        self.overs = self.field("Overs per innings", "10")
        self.date = self.field("Match date (YYYY-MM-DD)", datetime.now().strftime("%Y-%m-%d"))
        self.ground = self.field("Ground name")
        fields = (self.team1, self.team2, self.overs, self.date, self.ground)
        # Fully manual focus navigation: no implicit Kivy focus_next chain.
        # This avoids Android IME focus being advanced twice between rows.
        for i, w in enumerate(fields):
            w.focus_next = None
            w.focus_previous = None
            w.write_tab = False
            if i < len(fields) - 1:
                nxt = fields[i + 1]
                w.bind(on_text_validate=lambda instance, target=nxt: self._focus_field(target))
            else:
                w.bind(on_text_validate=lambda instance: setattr(instance, "focus", False))
            body.add_widget(w)
        self.league = Spinner(text="League Match", values=("League Match","Knockout","Quarter Final","Semi Final","Final","Friendly","Practice Match"),
                              size_hint_y=None, height=dp(48))
        self.session = Spinner(text="First Time", values=("First Time","Second Time"),
                               size_hint_y=None, height=dp(48))
        body.add_widget(self.league); body.add_widget(self.session)
        body.add_widget(self.btn("START NEW MATCH", self.start_match, GREEN, 56))
        body.add_widget(self.btn("RESUME SAVED MATCH", self.resume_match))
        body.add_widget(self.btn("MATCH HISTORY / SEARCH", self.history))
        body.add_widget(self.btn("EXIT APP", self.confirm_exit, (0.60,0.12,0.12,1)))
        body.add_widget(self.label("Offline • Autosave enabled • Two innings", 12, GOLD, 30))

    def _focus_field(self, target):
        def move(_dt):
            target.focus = True
        Clock.schedule_once(move, 0.12)

    def confirm_exit(self):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        box.add_widget(self.label("Are you sure you want to close Cricket Scorer?", 15, WHITE))
        pop = Popup(title="EXIT APP", content=box, size_hint=(.90,.38), auto_dismiss=False)
        actions = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(8))
        actions.add_widget(self.btn("CANCEL", pop.dismiss, PANEL))
        def exit_now():
            if self.match and self.data is not None:
                self.save_auto()
            pop.dismiss()
            self.stop()
        actions.add_widget(self.btn("EXIT", exit_now, (0.60,0.12,0.12,1)))
        box.add_widget(actions)
        pop.open()

    def popup_message(self, title, msg):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        box.add_widget(self.label(msg, 15, WHITE))
        pop = Popup(title=title, content=box, size_hint=(.9,.45))
        box.add_widget(self.btn("OK", pop.dismiss, GREEN))
        pop.open()

    def ask_text(self, title, hint, callback, initial=""):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        inp = self.field(hint, initial); box.add_widget(inp)
        pop = Popup(title=title, content=box, size_hint=(.9,.38))
        def done(*_):
            value=inp.text.strip()
            if value:
                pop.dismiss(); callback(value)
        box.add_widget(self.btn("CONTINUE", done, GREEN))
        box.add_widget(self.btn("CANCEL", pop.dismiss, PANEL))
        pop.open()

    def ask_choice(self, title, options, callback, allow_new=False):
        box=BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(6))
        sc=ScrollView()
        items=BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(5))
        items.bind(minimum_height=items.setter("height"))
        sc.add_widget(items); box.add_widget(sc)
        pop=Popup(title=title, content=box, size_hint=(.9,.8))
        def choose(v):
            pop.dismiss(); callback(v)
        for v in options:
            items.add_widget(self.btn(v, lambda x=v: choose(x), PANEL, 46))
        if allow_new:
            items.add_widget(self.btn("+ ADD NEW PLAYER", lambda: choose("__new__"), GREEN))
        items.add_widget(self.btn("CANCEL", pop.dismiss, PANEL))
        pop.open()

    def start_match(self):
        a,b=self.team1.text.strip(),self.team2.text.strip()
        try: limit=int(self.overs.text)
        except: limit=0
        if not a or not b or a.casefold()==b.casefold() or not 1<=limit<=1000:
            self.popup_message("Match details","Enter two different team names and valid overs (1–1000)."); return
        try: datetime.strptime(self.date.text.strip(), "%Y-%m-%d")
        except: self.popup_message("Date","Use YYYY-MM-DD date format."); return
        if not self.ground.text.strip():
            self.popup_message("Ground","Enter ground name."); return
        self.match=dict(match_id=str(uuid.uuid4()), teams=[a,b], limit=limit,
                        match_date=self.date.text.strip(), ground=self.ground.text.strip(),
                        league_type=self.league.text, match_session=self.session.text,
                        started_at=datetime.now().isoformat(timespec="seconds"),
                        innings=1, first_score=None, completed=[], finished=False)
        self.new_innings(); self.save_auto(); self.select_openers()

    def new_innings(self):
        self.data=dict(runs=0,wickets=0,balls=0,extras={'WD':0,'NB':0,'B':0,'LB':0},
                       bats={},bowls={},striker=None,non=None,bowler=None,history=[],
                       over_charged=0,over_bowler=None,pending='openers',
                       partnership={'batters':[],'runs':0,'balls':0},partnerships=[],
                       current_over=[],over_details=[])
        self.undo_stack=[]

    def select_openers(self, second_innings=False):
        title = "Second innings - Opening batter" if second_innings else "Opening batter"
        self.ask_text(title,"Enter striker name",lambda s:self._opener(s,"striker"))
    def _opener(self, name, slot):
        if name in self.data["bats"]:
            self.popup_message("Duplicate player","This batter already exists."); return self.select_openers()
        self.data["bats"][name]=dict(runs=0,balls=0,fours=0,sixes=0,out=False,dismissal="",dismissed_by="")
        self.data[slot]=name
        self.save_auto()
        if slot=="striker":
            self.ask_text("Opening batter","Enter non-striker name",lambda n:self._opener(n,"non"))
        else:
            self.data["partnership"]={"batters":[self.data["striker"],self.data["non"]],"runs":0,"balls":0}
            self.save_auto()
            self.select_bowler()

    def select_bowler(self):
        names=list(self.data["bowls"])
        self.ask_choice("Select bowler",names,self._bowler,True)
    def _bowler(self, name):
        if name=="__new__":
            self.ask_text("New bowler","Enter bowler name",self._new_bowler); return
        if not name: return
        if self.data.get("over_bowler") and self.data["balls"]%6==0 and name==self.data["over_bowler"]:
            self.popup_message("Bowling rule","Same bowler cannot bowl consecutive overs."); return self.select_bowler()
        self.data["bowler"]=name; self.data["over_bowler"]=name; self.data["pending"]=None
        self.save_auto(); self.score_screen()
    def _new_bowler(self,name):
        if name in self.data["bowls"]:
            self.popup_message("Duplicate","Bowler already exists."); return self.select_bowler()
        self.data["bowls"][name]=dict(balls=0,runs=0,wickets=0,maidens=0,dots=0); self._bowler(name)

    def score_screen(self):
        self.reset()
        body=self.scroll_page()
        self.header(body, "CRICKET SCORER")
        d=self.data; team=self.match["teams"][self.match["innings"]-1]
        score_heading = self.label(f"{team}   {d['runs']}/{d['wickets']}", 32, GOLD, 58)
        score_heading.bold = True
        live_time = self.label("LIVE TIME: --:--:--", 14, GOLD, 30)
        live_time.bold = True
        body.add_widget(live_time)
        if getattr(self, "_live_clock_event", None):
            self._live_clock_event.cancel()
        def update_live_time(_dt):
            live_time.text = "LIVE TIME: " + datetime.now().strftime("%I:%M:%S %p")
        update_live_time(0)
        self._live_clock_event = Clock.schedule_interval(update_live_time, 1)
        body.add_widget(self.label(f"DATE: {self.match['match_date']}   •   GROUND: {self.match['ground']}   •   TYPE: {self.match['league_type']}", 11, WHITE, 34))
        body.add_widget(score_heading)
        body.add_widget(self.label(f"INNINGS {self.match['innings']}  •  OVERS {d['balls']//6}.{d['balls']%6}/{self.match['limit']}  •  EXTRAS {sum(d['extras'].values())}  •  RR {d['runs']*6/d['balls'] if d['balls'] else 0:.2f}", 13, WHITE, 34))
        if self.match["innings"]==2 and self.match.get("first_score"):
            need=max(0,self.match["first_score"]["runs"]+1-d["runs"])
            left=max(0,self.match["limit"]*6-d["balls"])
            body.add_widget(self.label(f"TARGET {self.match['first_score']['runs']+1}  •  NEED {need} OFF {left} BALLS", 15, GOLD, 32))
        striker_label = self.label(f"★ STRIKER: {d['striker']}  ({d['bats'][d['striker']]['runs']}*)", 19, GOLD, 42)
        striker_label.bold = True
        body.add_widget(striker_label)
        body.add_widget(self.label(f"NON-STRIKER: {d['non']}  ({d['bats'][d['non']]['runs']})", 16, BLUE, 36))
        bw=d.get("bowler")
        if bw:
            bs=d["bowls"][bw]
            body.add_widget(self.label(f"BOWLER: {bw}  •  {bs['balls']//6}.{bs['balls']%6} overs  •  {bs['runs']} runs  •  {bs['wickets']} wickets",14,WHITE,32))
        body.add_widget(self.btn("BATTERS / BOWLING SCORECARD", self.live_scorecard, PANEL))
        body.add_widget(self.label("RUNS", 14, GOLD, 28))
        grid=GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(150))
        for n in (0,1,2,3,4,6):
            grid.add_widget(self.btn(str(n),lambda x=n:self.delivery(x),GREEN if n>=4 else BLUE,68))
        body.add_widget(grid)
        body.add_widget(self.label("EXTRAS & WICKETS",14,GOLD,28))
        for row in [
            [("WICKET",self.wicket),("WIDE",lambda:self.ask_extra("WD")),("WIDE + BYE",self.wide_bye)],
            [("NO BALL",lambda:self.ask_extra("NB")),("NB + BYE",lambda:self.no_ball_bye("B")),("NB + LEG BYE",lambda:self.no_ball_bye("LB"))],
            [("BYE",lambda:self.ask_extra("B")),("LEG BYE",lambda:self.ask_extra("LB")),("SWAP STRIKE",self.swap)]
        ]:
            g=GridLayout(cols=3, spacing=dp(5), size_hint_y=None, height=dp(56))
            for text,fn in row:g.add_widget(self.btn(text,fn,PANEL,52))
            body.add_widget(g)
        g=GridLayout(cols=2,spacing=dp(6),size_hint_y=None,height=dp(110))
        for text,fn in [("UNDO BALL",self.undo),("SELECT BOWLER",self.select_bowler),
                        ("END INNINGS",self.end_innings),("SAVE + PDF",self.export_pdf),
                        ("MATCH HISTORY",self.history),("MAIN MENU",self.home)]:
            g.add_widget(self.btn(text,fn,GREEN if text=="END INNINGS" else PANEL,50))
        body.add_widget(g)
        actions = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(52))
        actions.add_widget(self.btn("CANCEL MATCH", self.confirm_cancel_match, (0.58,0.16,0.18,1), 48))
        actions.add_widget(self.btn("EXIT APP", self.confirm_exit_app, (0.30,0.32,0.36,1), 48))
        body.add_widget(actions)
        over_label = self.label("CURRENT OVER: " + ("  ".join(d.get("current_over",[])) or "No ball yet"), 12, GOLD, 42)
        over_label.halign = "left"
        body.add_widget(over_label)
        live_pair = d.get("partnership", {}).get("batters", [])
        live_pair_text = " & ".join(live_pair) if live_pair else "Waiting for batters"
        live_part = d.get("partnership", {})
        partnership_label = self.label(f"CURRENT PARTNERSHIP: {live_pair_text}  |  {live_part.get('runs',0)} runs / {live_part.get('balls',0)} balls", 12, WHITE, 48)
        partnership_label.halign = "left"
        body.add_widget(partnership_label)

    def confirm_exit_app(self):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        box.add_widget(self.label("Exit Cricket Scorer? Your current match is autosaved and can be resumed later.", 14, WHITE))
        pop = Popup(title="EXIT APP", content=box, size_hint=(.9,.42))
        box.add_widget(self.btn("EXIT NOW", lambda: (pop.dismiss(), App.get_running_app().stop()), GREEN))
        box.add_widget(self.btn("CANCEL", pop.dismiss, PANEL))
        pop.open()

    def confirm_cancel_match(self):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        box.add_widget(self.label("Cancel this match and discard its current unsaved progress? This cannot be undone. Previous match history will remain.", 14, WHITE))
        pop = Popup(title="CANCEL MATCH", content=box, size_hint=(.92,.48))
        def discard():
            pop.dismiss()
            try:
                if os.path.exists(self.autosave): os.remove(self.autosave)
            except Exception as exc:
                print("Autosave cleanup failed:", repr(exc))
            self.match = None
            self.data = None
            self.undo_stack = []
            self.home()
        box.add_widget(self.btn("YES, CANCEL MATCH", discard, (0.58,0.16,0.18,1)))
        box.add_widget(self.btn("KEEP MATCH", pop.dismiss, PANEL))
        pop.open()

    def ready(self):
        d=self.data
        if self.match["finished"]: return False
        if self.match["innings"]==2 and self.match.get("first_score") and d["runs"]>self.match["first_score"]["runs"]:
            self.complete_match(); return False
        if d["balls"]>=self.match["limit"]*6 or d["wickets"]>=10:
            self.popup_message("Innings complete","End the innings to continue."); return False
        if not d["striker"] or not d["non"] or not d["bowler"]:
            self.popup_message("Players required","Select batters and bowler first."); return False
        return True

    def delivery(self,n): self.record(n,n,True,n%2==1,"RUN")
    def ask_extra(self,kind):
        self.ask_text(kind,"Total runs on this delivery (including extra)",lambda v:self._extra_value(kind,v))
    def _extra_value(self,kind,value):
        try: amount=int(value); assert 1<=amount<=20
        except: self.popup_message("Invalid","Enter a whole number from 1 to 20."); return
        if kind=="NB":
            completed_runs=amount-1
            self.record(amount,completed_runs,False,(completed_runs%2==1),"NB")
        else:
            legal=kind in ("B","LB")
            self.record(amount,0,legal,(kind in ("B","LB") and amount%2==1),kind)
    def wide_bye(self):
        self.ask_text("Wide + Bye","Total runs INCLUDING 1 wide (e.g. 2 = wide + 1 bye)",self._wide_value)
    def _wide_value(self,value):
        try: total=int(value); assert 1<=total<=21
        except: self.popup_message("Invalid","Enter a whole number from 1 to 21."); return
        self.record(total,0,False,((total-1)%2==1),"WD")
    def no_ball_bye(self,kind):
        self.ask_text("No ball + "+kind,"Completed bye/leg-bye runs (0–20)",lambda v:self._nb_value(kind,v))
    def _nb_value(self,kind,value):
        try: runs=int(value); assert 0<=runs<=20
        except: self.popup_message("Invalid","Enter a whole number from 0 to 20."); return
        self.record(runs+1,0,False,runs%2==1,"NB_"+kind)

    def wicket(self):
        if not self.ready(): return
        self.ask_choice("Dismissal type",["Bowled","Caught","LBW","Stumped","Run out","Hit wicket"],self._wicket_reason)
    def _wicket_reason(self,reason):
        if not reason:return
        if reason in ("Caught","Stumped","Run out"):
            self.ask_text("Fielder (optional)","Fielder name (optional)",lambda f:self._record_wicket(reason,f),initial="")
        else:self._record_wicket(reason,"")
    def _record_wicket(self,reason,fielder):
        self.record(0,0,True,False,"WICKET",True,reason + ((" ("+fielder+")") if fielder else ""))

    def record(self,total,bat_runs=0,legal=True,rotate=False,kind="RUN",wicket=False,dismissal=None):
        if not self.ready(): return
        d=self.data
        self.undo_stack.append(copy.deepcopy(d))
        batter=d["bats"][d["striker"]]; bowler=d["bowls"][d["bowler"]]
        d["runs"]+=total; batter["runs"]+=bat_runs; d["partnership"]["runs"]+=total
        if legal:d["partnership"]["balls"]+=1
        if legal or kind=="NB" or kind.startswith("NB_"):batter["balls"]+=1
        if bat_runs==4:batter["fours"]+=1
        if bat_runs==6:batter["sixes"]+=1
        if kind=="NB":
            d["extras"]["NB"]+=1
        elif kind in d["extras"]:d["extras"][kind]+=total
        elif kind.startswith("NB_"):
            d["extras"]["NB"]+=1; d["extras"][kind.split("_",1)[1]]+=total-1
        charged=(1 if kind.startswith("NB_") else 0) if kind in ("B","LB") or kind.startswith("NB_") else total
        bowler["runs"]+=charged; d["over_charged"]+=charged
        bowler.setdefault("dots",0)
        if legal:
            d["balls"]+=1; bowler["balls"]+=1
            if total==0: bowler["dots"]+=1
        if wicket:
            d["wickets"]+=1; batter["out"]=True; batter["dismissal"]=dismissal or "Out"
            batter["dismissed_by"]="" if str(dismissal).startswith("Run out") else d["bowler"]
            if not str(dismissal).startswith("Run out"):bowler["wickets"]+=1
            pair=copy.deepcopy(d["partnership"])
            if len(pair.get("batters",[]))==2:d["partnerships"].append(pair)
            d["partnership"]={"batters":[d["non"]] if d["non"] else [],"runs":0,"balls":0}
            d["striker"]=None
            self.data["pending"]="batter"
        elif rotate:d["striker"],d["non"]=d["non"],d["striker"]
        d["current_over"].append(self.ball_label(kind,total,bat_runs,wicket))
        over_ended = bool(legal and d["balls"] % 6 == 0)
        if over_ended:
            if d["over_charged"]==0:bowler["maidens"]+=1
            d["over_details"].append({"over":d["balls"]//6,"bowler":d["bowler"],"balls":d["current_over"][:],"runs":d["over_charged"]})
            d["current_over"]=[]; d["over_charged"]=0
            # Never swap a missing striker after a wicket. The incoming
            # batter is positioned in _new_batter() after this delivery.
            if not wicket and d.get("striker") and d.get("non"):
                d["striker"],d["non"]=d["non"],d["striker"]
            if d["balls"]<self.match["limit"]*6 and d["wickets"]<10:
                d["pending"]="batter" if wicket else "bowler"
                d["bowler"]=None
        self.save_auto()
        if self.match["innings"]==2 and d["runs"]>self.match["first_score"]["runs"]:
            self.complete_match(); return
        if d["balls"]>=self.match["limit"]*6 or d["wickets"]>=10:
            self.end_innings(auto=True); return
        if d.get("pending")=="batter":
            self.ask_new_batter()
        elif d.get("pending")=="bowler":
            self.select_bowler()
        else:self.score_screen()

    def ball_label(self,kind,total,bat_runs,wicket):
        if wicket:return "W"
        if kind=="RUN":return str(bat_runs)
        if kind=="WD":return "WD+"+str(total-1)
        if kind=="NB_B":return "NB+B"+str(total-1)
        if kind=="NB_LB":return "NB+LB"+str(total-1)
        return kind+str(total)

    def ask_new_batter(self):
        self.ask_text("New batter","Enter incoming batter name",self._new_batter)
    def _new_batter(self,name):
        name = str(name).strip()
        if not name:
            self.ask_new_batter(); return
        if name in self.data["bats"]:
            self.popup_message("Duplicate","Batter already exists."); return self.ask_new_batter()
        d=self.data
        d["bats"][name]=dict(runs=0,balls=0,fours=0,sixes=0,out=False,dismissal="",dismissed_by="")
        over_ended = d.get("balls",0)>0 and d.get("balls",0)%6==0 and d.get("bowler") is None
        survivor=d.get("non")
        if over_ended and survivor:
            # Surviving batter takes strike at the start of the new over.
            d["striker"],d["non"]=survivor,name
        else:
            d["striker"]=name
        d["partnership"]["batters"]=[x for x in (d.get("striker"),d.get("non")) if x]
        d["pending"]="bowler" if over_ended else None
        self.save_auto()
        if d["pending"]=="bowler":
            self.select_bowler()
        else:
            self.score_screen()

    def swap(self):
        self.data["striker"],self.data["non"]=self.data["non"],self.data["striker"]
        self.save_auto(); self.score_screen()
    def undo(self):
        if not self.undo_stack:
            self.popup_message("Undo","No delivery to undo."); return
        self.data=self.undo_stack.pop(); self.save_auto(); self.score_screen()

    def live_scorecard(self):
        if not self.match or not self.data:
            self.popup_message("Scorecard", "No match scorecard is available.")
            return
        innings = list(self.match.get("completed", []))
        if self.match.get("finished"):
            if not innings:
                innings = [self.snapshot()]
        else:
            current = self.snapshot()
            if len(innings) < self.match.get("innings", 1):
                innings.append(current)
            else:
                innings[-1] = current
        self.scorecard_popup(innings)

    def scorecard_popup(self, innings):
        root = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(7))
        sc = ScrollView(do_scroll_x=False)
        content = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8), padding=(dp(2), dp(2)))
        content.bind(minimum_height=content.setter("height"))

        teams = self.match.get("teams", ["Team A", "Team B"])
        def add_heading(txt, size=15, color=GOLD, height=dp(30)):
            w = Label(text=txt, color=color, font_size=dp(size), bold=True,
                      size_hint_y=None, height=height, halign="left", valign="middle")
            w.bind(size=lambda inst, val: setattr(inst, "text_size", val))
            content.add_widget(w)

        def add_info(txt, size=12, height=dp(25)):
            w = Label(text=txt, color=WHITE, font_size=dp(size), size_hint_y=None,
                      height=height, halign="left", valign="middle")
            w.bind(size=lambda inst, val: setattr(inst, "text_size", val))
            content.add_widget(w)

        def add_table(headers, rows, ratios, font=11):
            for row_index, values in enumerate([headers] + rows):
                line = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(30), spacing=dp(2))
                for j, value in enumerate(values):
                    cell = Label(text=str(value), color=(0.35,0.82,0.90,1) if row_index==0 else WHITE,
                                 bold=(row_index==0), font_size=dp(font),
                                 size_hint_x=ratios[j], halign="left" if j==0 else "center",
                                 valign="middle", shorten=True, shorten_from="right")
                    cell.bind(size=lambda inst, val: setattr(inst, "text_size", val))
                    line.add_widget(cell)
                content.add_widget(line)

        add_heading("CRICKET SCORER  |  COMPLETE MATCH SCORECARD", 16)
        add_info("MATCH: " + " vs ".join(teams))
        add_info(f"DATE: {self.match.get('match_date','')}     GROUND: {self.match.get('ground','')}")
        add_info("RESULT: " + str(self.match.get("result", "In progress")))
        for idx, inn in enumerate(innings):
            team = teams[idx] if idx < len(teams) else f"Team {idx+1}"
            overs = f"{inn.get('balls',0)//6}.{inn.get('balls',0)%6}"
            add_heading(f"INNINGS {idx+1} — {team}", 15, GOLD, dp(34))
            add_info(f"SCORE: {inn.get('runs',0)}/{inn.get('wickets',0)}     OVERS: {overs}", 13)
            add_heading("BATTING", 13, (0.35,0.82,0.90,1), dp(25))
            bat_rows=[]
            for name, st in inn.get("bats", {}).items():
                status = st.get("dismissal") if st.get("out") else "Not out"
                bat_rows.append([name, st.get("runs",0), st.get("balls",0), st.get("fours",0), st.get("sixes",0), status])
            add_table(["PLAYER","R","B","4s","6s","STATUS"], bat_rows, [0.34,0.10,0.10,0.10,0.10,0.26], 10)
            extras=inn.get("extras",{})
            add_info("EXTRAS: " + "   ".join(f"{k}: {v}" for k,v in extras.items()))
            add_info(f"TOTAL EXTRAS: {sum(extras.values())}")
            add_heading("BOWLING", 13, (0.35,0.82,0.90,1), dp(25))
            bowl_rows=[]
            for name, st in inn.get("bowls", {}).items():
                bowl_rows.append([name, f"{st.get('balls',0)//6}.{st.get('balls',0)%6}", st.get("maidens",0), st.get("runs",0), st.get("wickets",0), st.get("dots",0)])
            add_table(["BOWLER","O","M","R","W","DOTS"], bowl_rows, [0.34,0.12,0.10,0.12,0.10,0.22], 10)
            add_heading("PARTNERSHIPS", 13, (0.35,0.82,0.90,1), dp(25))
            partnership_rows = list(inn.get("partnerships", []))
            active_partnership = inn.get("partnership", {})
            active_pair = active_partnership.get("batters", [])
            if len(active_pair) == 2 and (active_partnership.get("runs", 0) or active_partnership.get("balls", 0)):
                partnership_rows.append(active_partnership)
            if partnership_rows:
                for part in partnership_rows:
                    label = "CURRENT" if part is active_partnership else "COMPLETED"
                    add_info(f"{label}: {' & '.join(part.get('batters',[]))}: {part.get('runs',0)} runs ({part.get('balls',0)} balls)")
            else:
                add_info("No partnership runs recorded yet.")
            add_heading("OVER-BY-OVER", 13, (0.35,0.82,0.90,1), dp(25))
            for over in inn.get("over_details",[]):
                add_info(f"Over {over.get('over','')} ({over.get('bowler','')}): {'  '.join(over.get('balls',[]))}  = {over.get('runs',0)} runs", 11, dp(28))
            partial = inn.get("current_over", [])
            if partial:
                over_no = inn.get("balls",0)//6 + 1
                bowler = inn.get("bowler") or "Bowler"
                add_info(f"Over {over_no} — IN PROGRESS ({bowler}): {'  '.join(partial)}  = {inn.get('over_charged',0)} runs so far", 11, dp(32))
            elif not inn.get("over_details"):
                add_info("No deliveries recorded yet.")
        sc.add_widget(content)
        root.add_widget(sc)
        close = self.btn("CLOSE", lambda: pop.dismiss(), GREEN, 48)
        root.add_widget(close)
        pop = Popup(title="Complete Match Scorecard", content=root, size_hint=(.96,.90))
        pop.open()

    def end_innings(self,auto=False):
        if not self.match or not self.data:return
        if self.match["innings"]==1:
            self.match["first_score"]=self.snapshot()
            self.match["completed"]=[self.match["first_score"]]
            self.match["innings"]=2; self.new_innings(); self.save_auto()
            # Open only one popup at a time on Android. The second-innings title
            # informs the scorer without stacking a message popup over the input popup.
            self.select_openers(second_innings=True)
        else:
            self.match["completed"]=[self.match["first_score"],self.snapshot()]
            self.complete_match()
    def snapshot(self):
        d=self.data
        return {k:copy.deepcopy(d[k]) for k in ("runs","wickets","balls","extras","bats","bowls","partnerships","over_details","partnership","current_over")} | {"bowler": d.get("bowler"), "over_charged": d.get("over_charged", 0)}
    def complete_match(self):
        if self.match["finished"]:return
        self.match["completed"]=[self.match.get("first_score") or self.snapshot(),self.snapshot()]
        a,b=self.match["completed"]
        if b["runs"]>a["runs"]:result=f"{self.match['teams'][1]} won by {10-b['wickets']} wickets"
        elif b["runs"]<a["runs"]:result=f"{self.match['teams'][0]} won by {a['runs']-b['runs']} runs"
        else:result="Match tied"
        self.match["result"]=result;self.match["finished"]=True
        self.archive_match();self.save_auto()
        self.reset(); body=self.scroll_page(); self.header(body,"MATCH COMPLETED")
        body.add_widget(self.label(result,22,GOLD,70))
        body.add_widget(self.btn("VIEW SCORECARD",self.live_scorecard,GREEN))
        body.add_widget(self.btn("EXPORT PDF",self.export_pdf))
        body.add_widget(self.btn("NEW MATCH",self.home,PANEL))
        body.add_widget(self.btn("MATCH HISTORY",self.history,PANEL))

    def save_auto(self):
        if not self.match or self.data is None:
            return False
        payload={"match":self.match,"data":self.data,"undo_stack":self.undo_stack,
                 "saved_at":datetime.now().isoformat(timespec="seconds")}
        try:
            os.makedirs(self.user_data_dir, exist_ok=True)
            temp_path=self.autosave+".tmp"
            with open(temp_path,"w",encoding="utf-8") as f:
                json.dump(payload,f,ensure_ascii=False)
                f.flush(); os.fsync(f.fileno())
            os.replace(temp_path,self.autosave)
            return True
        except Exception as exc:
            print("Autosave failed:",repr(exc))
            return False

    def resume_match(self):
        try:
            if not os.path.isfile(self.autosave):
                self.popup_message("Resume Match","No saved match was found on this installation. Start a match and it will autosave automatically.")
                return
            with open(self.autosave,encoding="utf-8") as f:
                p=json.load(f)
            if not isinstance(p,dict) or not isinstance(p.get("match"),dict) or not isinstance(p.get("data"),dict):
                raise ValueError("Saved match file is incomplete or damaged.")
            self.match=p["match"]
            self.data=p["data"]
            self.undo_stack=p.get("undo_stack",[])
            if not isinstance(self.undo_stack,list): self.undo_stack=[]
            d=self.data
            # Backward compatibility for autosaves created by earlier app builds.
            d.setdefault("extras",{"WD":0,"NB":0,"B":0,"LB":0})
            d.setdefault("bats",{}); d.setdefault("bowls",{})
            d.setdefault("partnership",{"batters":[],"runs":0,"balls":0})
            d.setdefault("partnerships",[]); d.setdefault("current_over",[])
            d.setdefault("over_details",[]); d.setdefault("pending",None)
            d.setdefault("striker",None); d.setdefault("non",None); d.setdefault("bowler",None)
            d.setdefault("runs",0); d.setdefault("wickets",0); d.setdefault("balls",0)
            self.root_box.clear_widgets()
            if self.match.get("finished"):
                self.show_completed_match()
            elif d.get("pending")=="openers" or not d.get("striker") or not d.get("non"):
                self.select_openers(second_innings=self.match.get("innings",1)==2)
            elif d.get("pending")=="bowler" or not d.get("bowler"):
                self.select_bowler()
            elif d.get("pending")=="batter":
                self.ask_new_batter()
            else:
                self.score_screen()
        except Exception as exc:
            self.popup_message("Resume Error",f"Saved match could not be opened.\n{type(exc).__name__}: {exc}")

    def show_completed_match(self):
        self.reset()
        body=self.scroll_page()
        self.header(body,"MATCH COMPLETED")
        body.add_widget(self.label(self.match.get("result","Match completed"),22,GOLD,70))
        body.add_widget(self.btn("VIEW SCORECARD",self.live_scorecard,GREEN))
        body.add_widget(self.btn("EXPORT PDF",self.export_pdf))
        body.add_widget(self.btn("NEW MATCH",self.home,PANEL))
        body.add_widget(self.btn("MATCH HISTORY",self.history,PANEL))

    def archive_match(self):
        records=self.load_history()
        if not any(x.get("match",{}).get("match_id")==self.match["match_id"] for x in records):
            records.insert(0,{"match":copy.deepcopy(self.match),"saved_at":datetime.now().isoformat(timespec="seconds")})
            with open(self.history_file,"w",encoding="utf-8") as f:json.dump(records,f,ensure_ascii=False,indent=2)
    def load_history(self):
        try:
            with open(self.history_file,encoding="utf-8") as f:
                x=json.load(f);return x if isinstance(x,list) else []
        except Exception:return []
    def history(self):
        records = self.load_history()
        box=BoxLayout(orientation="vertical",padding=dp(10),spacing=dp(8))
        search=self.field("Search team, date, ground or result")
        box.add_widget(search)
        status=self.label("Tap DELETE, then confirm on the same row.",12,GOLD,30)
        results=BoxLayout(orientation="vertical",size_hint_y=None,spacing=dp(5))
        results.bind(minimum_height=results.setter("height"))
        sc=ScrollView();sc.add_widget(results);box.add_widget(sc)
        box.add_widget(status)
        pop=Popup(title="MATCH HISTORY / SEARCH",content=box,size_hint=(.96,.88))
        armed = {"key": None}

        def record_key(rec):
            m=rec.get("match",{})
            mid=m.get("match_id")
            return ("id", str(mid)) if mid is not None else ("saved", str(rec.get("saved_at", "")), json.dumps(m, sort_keys=True, ensure_ascii=False))

        def populate(*_):
            results.clear_widgets()
            q=search.text.casefold().strip()
            for rec in records:
                m=rec.get("match",{}); teams=" vs ".join(m.get("teams",[]))
                searchable=" ".join([m.get("match_date",""),teams,m.get("ground",""),m.get("result",""),m.get("league_type","")]).casefold()
                if q and q not in searchable: continue
                row=BoxLayout(orientation="horizontal",size_hint_y=None,height=dp(62),spacing=dp(4))
                row.add_widget(self.btn(f"{m.get('match_date','')} | {teams}\n{m.get('ground','')} | {m.get('result','In progress')}",lambda r=rec:self.open_history_record(r,pop),PANEL,62))
                row.add_widget(self.btn("VIEW\nSCORECARD",lambda r=rec:self.open_history_scorecard(r,pop),GREEN,62))
                key=record_key(rec)
                is_armed = armed["key"] == key
                delete_label = "CONFIRM?" if is_armed else "DELETE"
                delete_color = (0.78,0.05,0.05,1) if is_armed else (0.60,0.10,0.10,1)
                row.add_widget(self.btn(delete_label,lambda r=rec,k=key:self.delete_history_record(r,k,records,armed,populate,status),delete_color,62))
                results.add_widget(row)

        search.bind(text=populate);populate()
        box.add_widget(self.btn("CLOSE",pop.dismiss,GREEN))
        pop.open()

    def delete_history_record(self, rec, key, records_view, armed, refresh_callback, status_label):
        # Inline two-tap confirmation avoids nested Android Popup crashes.
        if armed.get("key") != key:
            armed["key"] = key
            status_label.text = "Tap CONFIRM? on this match to delete it."
            refresh_callback()
            return
        try:
            target=rec.get("match",{})
            target_id=target.get("match_id")
            current=self.load_history()
            def same_record(item):
                m=item.get("match",{})
                if target_id is not None:
                    return str(m.get("match_id")) == str(target_id)
                return (item.get("saved_at")==rec.get("saved_at") and m==target)
            updated=[item for item in current if not same_record(item)]
            if len(updated) == len(current):
                raise ValueError("Selected match was not found in history.")
            # Write the complete updated history before changing the UI list.
            with open(self.history_file,"w",encoding="utf-8") as f:
                json.dump(updated,f,ensure_ascii=False,indent=2)
                f.flush()
                os.fsync(f.fileno())
            records_view[:] = updated
            armed["key"] = None
            refresh_callback()
            status_label.text = "Match successfully deleted from history."
        except Exception as e:
            armed["key"] = None
            refresh_callback()
            status_label.text = "Delete failed: " + str(e)

    def open_history_record(self, rec, history_popup):
        # Dismiss the list before opening a detail popup on Android.
        history_popup.dismiss()
        Clock.schedule_once(lambda _dt: self.show_history_record(rec), 0.20)

    def open_history_scorecard(self, rec, history_popup):
        history_popup.dismiss()
        Clock.schedule_once(lambda _dt: self.show_history_scorecard(rec), 0.20)

    def show_history_scorecard(self, rec):
        saved_match = self.match
        try:
            self.match = copy.deepcopy(rec.get("match", {}))
            innings = self.match.get("completed", [])
            if not innings:
                self.popup_message("Scorecard", "This history record has no saved innings details.")
                return
            self.scorecard_popup(innings)
        finally:
            self.match = saved_match

    def text_popup(self, title, text):
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        scroll = ScrollView(do_scroll_x=False)
        label = Label(text=str(text), color=WHITE, font_size=dp(13),
                      size_hint_y=None, halign="left", valign="top")
        label.bind(width=lambda inst, width: setattr(inst, "text_size", (width-dp(12), None)))
        label.bind(texture_size=lambda inst, size: setattr(inst, "height", size[1]+dp(12)))
        scroll.add_widget(label)
        box.add_widget(scroll)
        popup = Popup(title=title, content=box, size_hint=(.96,.90))
        box.add_widget(self.btn("CLOSE", popup.dismiss, GREEN, 48))
        popup.open()

    def show_history_record(self,rec):
        m=rec.get("match",{})
        lines=[f"{' vs '.join(m.get('teams',[]))}",f"Date: {m.get('match_date','')} | Ground: {m.get('ground','')}",f"Result: {m.get('result','In progress')}"]
        teams = m.get("teams", ["Team A", "Team B"])
        for i,inn in enumerate(m.get("completed",[])):
            team = teams[i] if i < len(teams) else f"Team {i+1}"
            lines += [f"\nINNINGS {i+1} — {team}: {inn.get('runs',0)}/{inn.get('wickets',0)} ({inn.get('balls',0)//6}.{inn.get('balls',0)%6})"]
            lines.append("BATTING")
            for name,s in inn.get("bats",{}).items():
                status = s.get("dismissal") if s.get("out") else "Not out"
                lines.append(f"{name}: {s.get('runs',0)} ({s.get('balls',0)}) | 4s {s.get('fours',0)} | 6s {s.get('sixes',0)} | {status}")
            lines.append("Extras: "+str(inn.get("extras",{})))
            lines.append("BOWLING")
            for name,s in inn.get("bowls",{}).items():
                lines.append(f"{name}: {s.get('balls',0)//6}.{s.get('balls',0)%6} overs | {s.get('runs',0)} runs | {s.get('wickets',0)} wickets | Dots: {s.get('dots',0)}")
            partnership_rows = list(inn.get("partnerships", []))
            active = inn.get("partnership", {})
            if len(active.get("batters", [])) == 2 and (active.get("runs", 0) or active.get("balls", 0)):
                partnership_rows.append(active)
            lines.append("PARTNERSHIPS")
            for part in partnership_rows:
                label = "CURRENT" if part is active else "COMPLETED"
                lines.append(f"{label}: {' & '.join(part.get('batters', []))}: {part.get('runs',0)} runs ({part.get('balls',0)} balls)")
        self.text_popup("Full match history", "\n".join(lines))

    def export_pdf(self):
        try:
            if not self.match or not self.data:
                self.popup_message("PDF Export", "There is no match to export.")
                return
            innings = list(self.match.get("completed", []))
            current = self.snapshot()
            if self.match.get("finished"):
                if not innings:
                    innings = [current]
            elif len(innings) < self.match.get("innings", 1):
                innings.append(current)
            else:
                innings[-1] = current

            filename = "Cricket_Scorecard_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".pdf"
            saved_paths = []
            # Preferred: public Downloads folder on Android (requires storage permission).
            try:
                from android.storage import primary_external_storage_path
                downloads = os.path.join(primary_external_storage_path(), "Download")
                os.makedirs(downloads, exist_ok=True)
                public_path = os.path.join(downloads, filename)
                write_professional_scorecard_pdf(public_path, self.match, innings)
                if os.path.isfile(public_path) and os.path.getsize(public_path) > 300:
                    saved_paths.append(public_path)
            except Exception as external_error:
                print("Public Downloads save unavailable:", repr(external_error))

            # Always keep a private copy as a fallback and as a reliable app backup.
            os.makedirs(self.user_data_dir, exist_ok=True)
            private_path = os.path.join(self.user_data_dir, filename)
            if not saved_paths:
                write_professional_scorecard_pdf(private_path, self.match, innings)
                if not os.path.isfile(private_path) or os.path.getsize(private_path) < 300:
                    raise IOError("PDF file could not be created.")
                saved_paths.append(private_path)

            location = saved_paths[0]
            self.popup_message("PDF SAVED", "Professional scorecard PDF created successfully.\\n\\n"
                                + filename + "\\n\\nLocation:\\n" + location)
        except Exception as exc:
            try:
                self.popup_message("PDF EXPORT ERROR", f"{type(exc).__name__}: {exc}")
            except Exception:
                print("PDF export failed:", repr(exc))


if __name__ == "__main__":
    CricketScorerAndroid().run()
