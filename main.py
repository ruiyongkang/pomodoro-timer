#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
桌面番茄钟 - Desktop Pomodoro Timer
Built with Python + tkinter, using after() for thread-safe timing.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
import math
from datetime import datetime, timedelta


class PomodoroTimer:
    """核心番茄钟逻辑（纯状态机，不含线程）"""

    COLORS = {
        "work": {
            "bg": "#2C2C2C",
            "fg": "#FFFFFF",
            "accent": "#E74C3C",
            "accent2": "#C0392B",
            "progress": "#E74C3C",
            "card": "#363636",
            "text": "#ECECEC",
            "subtext": "#AAAAAA",
        },
        "short_break": {
            "bg": "#2C2C2C",
            "fg": "#FFFFFF",
            "accent": "#27AE60",
            "accent2": "#1E8449",
            "progress": "#27AE60",
            "card": "#363636",
            "text": "#ECECEC",
            "subtext": "#AAAAAA",
        },
        "long_break": {
            "bg": "#2C2C2C",
            "fg": "#FFFFFF",
            "accent": "#2980B9",
            "accent2": "#1A5276",
            "progress": "#2980B9",
            "card": "#363636",
            "text": "#ECECEC",
            "subtext": "#AAAAAA",
        },
    }

    MODES = {
        "work": "专注",
        "short_break": "短休息",
        "long_break": "长休息",
    }

    def __init__(self):
        self.config_file = self._get_config_path()
        self.settings = self.load_settings()
        self.history_file = self._get_history_path()
        self.session_history = self.load_history()

        self.mode = "work"
        self.is_running = False
        self.is_paused = False
        self.pomodoro_count = 0
        self.daily_count = 0
        self.today = datetime.now().strftime("%Y-%m-%d")
        self._check_daily_reset()
        self._reset_time()

    def _get_config_path(self):
        app_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(app_dir, "pomodoro_config.json")

    def _get_history_path(self):
        app_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(app_dir, "pomodoro_history.json")

    def _reset_time(self):
        if self.mode == "work":
            self.total_time = self.settings["work_time"] * 60
        elif self.mode == "short_break":
            self.total_time = self.settings["short_break"] * 60
        else:
            self.total_time = self.settings["long_break"] * 60
        self.time_left = self.total_time

    def load_settings(self):
        defaults = {
            "work_time": 25,
            "short_break": 5,
            "long_break": 15,
            "long_break_interval": 4,
            "auto_start_break": False,
            "auto_start_work": False,
            "sound_enabled": True,
        }
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    defaults.update(loaded)
        except Exception:
            pass
        return defaults

    def save_settings(self):
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存设置失败: {e}")

    def load_history(self):
        try:
            if os.path.exists(self.history_file):
                with open(self.history_file, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception:
            pass
        return {}

    def save_history(self):
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self.session_history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存历史失败: {e}")

    def _check_daily_reset(self):
        today = datetime.now().strftime("%Y-%m-%d")
        if today != self.today:
            self.today = today
            self.daily_count = 0

    def set_mode(self, mode):
        if self.is_running:
            return False
        self.mode = mode
        self._reset_time()
        self.is_paused = False
        return True

    def start(self):
        if self.is_running:
            return False
        if self.time_left <= 0:
            self._reset_time()
        self.is_running = True
        self.is_paused = False
        return True

    def pause(self):
        if not self.is_running:
            return
        self.is_paused = not self.is_paused

    def reset(self):
        self.is_running = False
        self.is_paused = False
        self._reset_time()

    def tick(self):
        if not self.is_running or self.is_paused:
            return None
        self.time_left -= 1
        if self.time_left <= 0:
            self.is_running = False
            return self._finish()
        return None

    def _finish(self):
        if self.mode == "work":
            self.pomodoro_count += 1
            self.daily_count += 1
            self._record_session()
            self.save_history()

            if self.pomodoro_count % self.settings["long_break_interval"] == 0:
                next_mode = "long_break"
            else:
                next_mode = "short_break"
            return ("work", next_mode)
        else:
            return (self.mode, "work")

    def _record_session(self):
        today = datetime.now().strftime("%Y-%m-%d")
        if today not in self.session_history:
            self.session_history[today] = []
        self.session_history[today].append({
            "time": datetime.now().strftime("%H:%M:%S"),
            "duration": self.settings["work_time"],
        })

    def get_time_str(self):
        minutes = self.time_left // 60
        seconds = self.time_left % 60
        return f"{minutes:02d}:{seconds:02d}"

    def get_progress(self):
        if self.total_time <= 0:
            return 0
        return 1 - (self.time_left / self.total_time)

    def get_stats(self):
        total = sum(len(sessions) for sessions in self.session_history.values())
        days = len(self.session_history)
        today_count = len(self.session_history.get(self.today, []))
        streak = self._calc_streak()
        return {"total": total, "days": days, "streak": streak, "today": today_count}

    def _calc_streak(self):
        streak = 0
        current = datetime.now()
        while True:
            day = current.strftime("%Y-%m-%d")
            if day in self.session_history and len(self.session_history[day]) > 0:
                streak += 1
                current -= timedelta(days=1)
            else:
                break
        return streak

    def play_sound(self):
        if not self.settings["sound_enabled"]:
            return
        try:
            import winsound
            import time
            for _ in range(3):
                winsound.Beep(800, 300)
                time.sleep(0.1)
            winsound.Beep(1200, 500)
        except Exception:
            print("\a")


class PomodoroApp:
    """主应用窗口"""

    WINDOW_WIDTH = 420
    WINDOW_HEIGHT = 620

    def __init__(self):
        self.timer = PomodoroTimer()
        self.after_id = None

        self.root = tk.Tk()
        self.root.title("番茄钟")
        self.root.geometry(f"{self.WINDOW_WIDTH}x{self.WINDOW_HEIGHT}")
        self.root.resizable(False, False)
        self.root.configure(bg=self.timer.COLORS["work"]["bg"])
        self._center_window()

        self._build_ui()
        self._bind_shortcuts()
        self._update_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _center_window(self):
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = (screen_w - self.WINDOW_WIDTH) // 2
        y = (screen_h - self.WINDOW_HEIGHT) // 2
        self.root.geometry(f"+{x}+{y}")

    # ---------- UI 构建 ----------

    def _build_ui(self):
        self.main_frame = tk.Frame(self.root, bg=self.timer.COLORS["work"]["bg"])
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        self._build_header()
        self._build_timer_display()
        self._build_controls()
        self._build_mode_switcher()
        self._build_stats_bar()
        self._build_settings_btn()

    def _get_colors(self):
        return self.timer.COLORS[self.timer.mode]

    def _build_header(self):
        header = tk.Frame(self.main_frame, bg=self._get_colors()["bg"])
        header.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            header,
            text="番茄钟",
            font=("Microsoft YaHei", 18, "bold"),
            bg=self._get_colors()["bg"],
            fg=self._get_colors()["fg"],
        ).pack(side=tk.LEFT)

        self.mode_label = tk.Label(
            header,
            text=self.timer.MODES[self.timer.mode],
            font=("Microsoft YaHei", 11, "bold"),
            bg=self._get_colors()["accent"],
            fg="#FFFFFF",
            padx=14,
            pady=3,
        )
        self.mode_label.pack(side=tk.RIGHT, pady=2)

    def _build_timer_display(self):
        timer_frame = tk.Frame(self.main_frame, bg=self._get_colors()["bg"])
        timer_frame.pack(expand=True, fill=tk.BOTH, pady=20)

        canvas_size = 260
        self.canvas = tk.Canvas(
            timer_frame, width=canvas_size, height=canvas_size,
            bg=self._get_colors()["bg"], highlightthickness=0,
        )
        self.canvas.pack(expand=True)

        self.cx = canvas_size // 2
        self.cy = canvas_size // 2
        self.radius = 110
        self._draw_timer_bg()

        self.time_display = tk.Label(
            timer_frame, text="25:00",
            font=("Microsoft YaHei", 52, "bold"),
            bg=self._get_colors()["bg"], fg=self._get_colors()["fg"],
        )
        self.time_display.place(relx=0.5, rely=0.42, anchor=tk.CENTER)

        self.status_label = tk.Label(
            timer_frame, text="",
            font=("Microsoft YaHei", 10),
            bg=self._get_colors()["bg"], fg=self._get_colors()["subtext"],
        )
        self.status_label.place(relx=0.5, rely=0.54, anchor=tk.CENTER)

        self.tomato_icons = tk.Label(
            timer_frame, text="",
            font=("Segoe UI", 14),
            bg=self._get_colors()["bg"], fg=self._get_colors()["accent"],
        )
        self.tomato_icons.place(relx=0.5, rely=0.64, anchor=tk.CENTER)

    def _draw_timer_bg(self):
        self.canvas.delete("bg")
        self.canvas.create_oval(
            self.cx - self.radius, self.cy - self.radius,
            self.cx + self.radius, self.cy + self.radius,
            outline="#444444", width=8, tags="bg",
        )

    def _draw_progress(self, progress):
        self.canvas.delete("progress")
        if progress > 0:
            self.canvas.create_arc(
                self.cx - self.radius, self.cy - self.radius,
                self.cx + self.radius, self.cy + self.radius,
                start=90, extent=progress * 360,
                outline=self._get_colors()["progress"], width=8,
                style=tk.ARC, tags="progress",
            )

    def _build_controls(self):
        self.controls_frame = tk.Frame(self.main_frame, bg=self._get_colors()["bg"])
        self.controls_frame.pack(pady=10)

        btn_style = {
            "font": ("Microsoft YaHei", 12, "bold"),
            "width": 8, "height": 1, "border": 0, "cursor": "hand2",
        }

        self.start_btn = tk.Button(
            self.controls_frame, text="开始",
            bg=self._get_colors()["accent"], fg="#FFFFFF",
            activebackground=self._get_colors()["accent2"],
            activeforeground="#FFFFFF",
            command=self._on_start, **btn_style,
        )
        self.start_btn.pack(side=tk.LEFT, padx=5)

        self.pause_btn = tk.Button(
            self.controls_frame, text="暂停",
            bg="#7F8C8D", fg="#FFFFFF",
            activebackground="#636E72", activeforeground="#FFFFFF",
            state=tk.DISABLED, command=self._on_pause, **btn_style,
        )
        self.pause_btn.pack(side=tk.LEFT, padx=5)

        self.reset_btn = tk.Button(
            self.controls_frame, text="重置",
            bg="#555555", fg="#FFFFFF",
            activebackground="#444444", activeforeground="#FFFFFF",
            command=self._on_reset, **btn_style,
        )
        self.reset_btn.pack(side=tk.LEFT, padx=5)

    def _build_mode_switcher(self):
        mode_frame = tk.Frame(self.main_frame, bg=self._get_colors()["bg"])
        mode_frame.pack(pady=5)

        btn_style = {
            "font": ("Microsoft YaHei", 10),
            "width": 10, "height": 1, "border": 0, "cursor": "hand2",
        }

        self.work_mode_btn = tk.Button(
            mode_frame, text="专注",
            bg=self.timer.COLORS["work"]["accent"], fg="#FFFFFF",
            activebackground=self.timer.COLORS["work"]["accent2"],
            activeforeground="#FFFFFF",
            command=lambda: self._switch_mode("work"), **btn_style,
        )
        self.work_mode_btn.pack(side=tk.LEFT, padx=3)

        self.short_break_btn = tk.Button(
            mode_frame, text="短休息",
            bg="#444444", fg="#CCCCCC",
            activebackground="#555555", activeforeground="#FFFFFF",
            command=lambda: self._switch_mode("short_break"), **btn_style,
        )
        self.short_break_btn.pack(side=tk.LEFT, padx=3)

        self.long_break_btn = tk.Button(
            mode_frame, text="长休息",
            bg="#444444", fg="#CCCCCC",
            activebackground="#555555", activeforeground="#FFFFFF",
            command=lambda: self._switch_mode("long_break"), **btn_style,
        )
        self.long_break_btn.pack(side=tk.LEFT, padx=3)

    def _build_stats_bar(self):
        stats_frame = tk.Frame(self.main_frame, bg=self._get_colors()["bg"])
        stats_frame.pack(fill=tk.X, pady=(15, 5))

        self.stats_total = tk.Label(
            stats_frame, text="总计: 0",
            font=("Microsoft YaHei", 10),
            bg=self._get_colors()["bg"], fg=self._get_colors()["subtext"],
        )
        self.stats_total.pack(side=tk.LEFT)

        self.stats_streak = tk.Label(
            stats_frame, text="连续: 0 天",
            font=("Microsoft YaHei", 10),
            bg=self._get_colors()["bg"], fg=self._get_colors()["subtext"],
        )
        self.stats_streak.pack(side=tk.RIGHT, padx=(0, 15))

        self.stats_today = tk.Label(
            stats_frame, text="今日: 0",
            font=("Microsoft YaHei", 10),
            bg=self._get_colors()["bg"], fg=self._get_colors()["subtext"],
        )
        self.stats_today.pack(side=tk.RIGHT)

    def _build_settings_btn(self):
        bottom = tk.Frame(self.main_frame, bg=self._get_colors()["bg"])
        bottom.pack(fill=tk.X, pady=(5, 0))
        tk.Button(
            bottom, text="设置",
            font=("Microsoft YaHei", 9),
            bg=self._get_colors()["bg"], fg=self._get_colors()["subtext"],
            activebackground="#444444", activeforeground="#FFFFFF",
            border=0, cursor="hand2",
            command=self._open_settings,
        ).pack(side=tk.RIGHT)

    # ---------- 计时器核心 ----------

    def _start_timer_loop(self):
        if self.after_id:
            self.root.after_cancel(self.after_id)
        self._timer_tick()

    def _timer_tick(self):
        if not self.timer.is_running:
            return

        result = self.timer.tick()
        self._update_ui()

        time_str = self.timer.get_time_str()
        display_mode = self.timer.MODES[self.timer.mode]
        if self.timer.is_paused:
            self.root.title(f"[暂停] {time_str} - {display_mode}")
        else:
            self.root.title(f"{time_str} - {display_mode}")

        if result is not None:
            finished_mode, next_mode = result
            self.timer.play_sound()
            self._show_notification(finished_mode, next_mode)

            auto_start = False
            if finished_mode == "work" and self.timer.settings["auto_start_break"]:
                auto_start = True
            elif finished_mode != "work" and self.timer.settings["auto_start_work"]:
                auto_start = True

            if auto_start:
                self.timer.set_mode(next_mode)
                self.timer.start()
                self._start_timer_loop()
            else:
                self.timer.set_mode(next_mode)
                self._update_ui()
            return

        self.after_id = self.root.after(1000, self._timer_tick)

    def _on_start(self):
        if not self.timer.is_running:
            self.timer.start()
            self._start_timer_loop()
            self._update_ui()

    def _on_pause(self):
        self.timer.pause()
        if not self.timer.is_running:
            if self.after_id:
                self.root.after_cancel(self.after_id)
                self.after_id = None
        self._update_ui()

    def _on_reset(self):
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.timer.reset()
        self.root.title("番茄钟")
        self._update_ui()

    def _switch_mode(self, mode):
        if self.timer.is_running:
            return
        self.timer.set_mode(mode)
        self.root.title("番茄钟")
        self._update_ui()

    # ---------- UI 更新 ----------

    def _update_ui(self):
        colors = self._get_colors()
        timer = self.timer

        self.time_display.configure(text=timer.get_time_str(), fg=colors["fg"])
        self._draw_progress(timer.get_progress())

        if timer.is_running and timer.is_paused:
            self.status_label.configure(text="已暂停", fg="#F39C12")
        elif timer.is_running:
            self.status_label.configure(text="运行中...", fg=colors["progress"])
        else:
            self.status_label.configure(text="")

        completed = timer.pomodoro_count % timer.settings["long_break_interval"]
        self.tomato_icons.configure(text="\U0001F345" * min(completed, 10))

        self.mode_label.configure(text=timer.MODES[timer.mode], bg=colors["accent"])

        if timer.is_running:
            self.start_btn.configure(state=tk.DISABLED)
            self.pause_btn.configure(
                state=tk.NORMAL,
                text="继续" if timer.is_paused else "暂停",
            )
        else:
            self.start_btn.configure(state=tk.NORMAL)
            self.pause_btn.configure(state=tk.DISABLED, text="暂停")

        self.root.configure(bg=colors["bg"])
        self.main_frame.configure(bg=colors["bg"])
        self.canvas.configure(bg=colors["bg"])
        self.controls_frame.configure(bg=colors["bg"])
        self.tomato_icons.configure(bg=colors["bg"])
        self.status_label.configure(bg=colors["bg"])

        stats = timer.get_stats()
        self.stats_total.configure(text=f"总计: {stats['total']}", bg=colors["bg"])
        self.stats_today.configure(text=f"今日: {stats['today']}", bg=colors["bg"])
        self.stats_streak.configure(text=f"连续: {stats['streak']} 天", bg=colors["bg"])

        self._update_mode_buttons()

    def _update_mode_buttons(self):
        for mode, btn in [("work", self.work_mode_btn),
                          ("short_break", self.short_break_btn),
                          ("long_break", self.long_break_btn)]:
            c = self.timer.COLORS[mode]
            if mode == self.timer.mode:
                btn.configure(bg=c["accent"], fg="#FFFFFF")
            else:
                btn.configure(bg="#444444", fg="#CCCCCC")

    # ---------- 通知 ----------

    def _show_notification(self, finished_mode, next_mode):
        top = tk.Toplevel(self.root)
        top.title("时间到！")
        top.geometry("300x180")
        top.resizable(False, False)
        top.configure(bg="#2C2C2C")
        top.transient(self.root)
        top.grab_set()
        top.lift()
        top.focus_force()

        x = self.root.winfo_x() + (self.WINDOW_WIDTH - 300) // 2
        y = self.root.winfo_y() + (self.WINDOW_HEIGHT - 180) // 2
        top.geometry(f"+{x}+{y}")

        if finished_mode == "work":
            count = self.timer.pomodoro_count
            msg = f"专注完成！\n已完成 {count} 个番茄"
        else:
            msg = "休息结束！\n该开始专注了！"

        tk.Label(
            top, text="⏰",
            font=("Segoe UI", 36),
            bg="#2C2C2C",
        ).pack(pady=(12, 2))

        tk.Label(
            top, text=msg,
            font=("Microsoft YaHei", 11),
            bg="#2C2C2C", fg="#ECECEC",
            justify=tk.CENTER,
        ).pack(pady=5)

        next_text = f"下一步: {self.timer.MODES[next_mode]}"
        tk.Label(
            top, text=next_text,
            font=("Microsoft YaHei", 10),
            bg="#2C2C2C", fg="#AAAAAA",
        ).pack()

        tk.Button(
            top, text="知道了",
            font=("Microsoft YaHei", 11, "bold"),
            bg="#27AE60", fg="#FFFFFF",
            activebackground="#1E8449", activeforeground="#FFFFFF",
            border=0, padx=30, pady=4, cursor="hand2",
            command=top.destroy,
        ).pack(pady=8)

        top.after(5000, lambda: top.destroy() if top.winfo_exists() else None)

    # ---------- 设置 ----------

    def _open_settings(self):
        self._settings_dialog()

    def _settings_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("设置")
        dialog.geometry("360x440")
        dialog.resizable(False, False)
        dialog.configure(bg="#2C2C2C")
        dialog.transient(self.root)
        dialog.grab_set()

        x = self.root.winfo_x() + (self.WINDOW_WIDTH - 360) // 2
        y = self.root.winfo_y() + (self.WINDOW_HEIGHT - 440) // 2
        dialog.geometry(f"+{x}+{y}")

        main = tk.Frame(dialog, bg="#2C2C2C", padx=20, pady=15)
        main.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            main, text="番茄钟设置",
            font=("Microsoft YaHei", 15, "bold"),
            bg="#2C2C2C", fg="#ECECEC",
        ).pack(anchor=tk.W, pady=(0, 15))

        # 时间设置
        card = tk.Frame(main, bg="#363636", padx=15, pady=12)
        card.pack(fill=tk.X, pady=4)

        tk.Label(
            card, text="时长设置",
            font=("Microsoft YaHei", 11, "bold"),
            bg="#363636", fg="#ECECEC",
        ).pack(anchor=tk.W, pady=(0, 8))

        self._add_setting_row(card, "专注 (分):", "work_time", 1, 60)
        self._add_setting_row(card, "短休息 (分):", "short_break", 1, 30)
        self._add_setting_row(card, "长休息 (分):", "long_break", 1, 60)
        self._add_setting_row(card, "番茄数 → 长休息:", "long_break_interval", 1, 10)

        # 自动行为
        card2 = tk.Frame(main, bg="#363636", padx=15, pady=12)
        card2.pack(fill=tk.X, pady=(10, 4))

        tk.Label(
            card2, text="自动行为",
            font=("Microsoft YaHei", 11, "bold"),
            bg="#363636", fg="#ECECEC",
        ).pack(anchor=tk.W, pady=(0, 8))

        self.auto_break_var = tk.BooleanVar(value=self.timer.settings["auto_start_break"])
        tk.Checkbutton(
            card2, text="专注结束后自动开始休息",
            variable=self.auto_break_var,
            bg="#363636", fg="#CCCCCC", selectcolor="#444444",
            activebackground="#363636", activeforeground="#ECECEC",
            font=("Microsoft YaHei", 10),
            command=lambda: setattr(self.timer.settings, "auto_start_break", self.auto_break_var.get()),
        ).pack(anchor=tk.W, pady=2)

        self.auto_work_var = tk.BooleanVar(value=self.timer.settings["auto_start_work"])
        tk.Checkbutton(
            card2, text="休息结束后自动开始专注",
            variable=self.auto_work_var,
            bg="#363636", fg="#CCCCCC", selectcolor="#444444",
            activebackground="#363636", activeforeground="#ECECEC",
            font=("Microsoft YaHei", 10),
            command=lambda: setattr(self.timer.settings, "auto_start_work", self.auto_work_var.get()),
        ).pack(anchor=tk.W, pady=2)

        self.sound_var = tk.BooleanVar(value=self.timer.settings["sound_enabled"])
        tk.Checkbutton(
            card2, text="启用提示音",
            variable=self.sound_var,
            bg="#363636", fg="#CCCCCC", selectcolor="#444444",
            activebackground="#363636", activeforeground="#ECECEC",
            font=("Microsoft YaHei", 10),
            command=lambda: setattr(self.timer.settings, "sound_enabled", self.sound_var.get()),
        ).pack(anchor=tk.W, pady=2)

        # 统计
        stats = self.timer.get_stats()
        stats_card = tk.Frame(main, bg="#363636", padx=15, pady=12)
        stats_card.pack(fill=tk.X, pady=(10, 4))

        tk.Label(
            stats_card, text="统计信息",
            font=("Microsoft YaHei", 11, "bold"),
            bg="#363636", fg="#ECECEC",
        ).pack(anchor=tk.W, pady=(0, 4))

        stat_text = f"总计完成: {stats['total']} 个番茄\n"
        stat_text += f"活跃天数: {stats['days']} 天\n"
        stat_text += f"连续天数: {stats['streak']} 天\n"
        stat_text += f"今日完成: {stats['today']} 个"

        tk.Label(
            stats_card, text=stat_text,
            font=("Microsoft YaHei", 10),
            bg="#363636", fg="#AAAAAA",
            justify=tk.LEFT,
        ).pack(anchor=tk.W)

        # 按钮
        btn_frame = tk.Frame(main, bg="#2C2C2C")
        btn_frame.pack(fill=tk.X, pady=(12, 0))

        def save_and_close():
            self.timer.save_settings()
            if not self.timer.is_running:
                self.timer.set_mode(self.timer.mode)
                self._update_ui()
            dialog.destroy()

        tk.Button(
            btn_frame, text="保存",
            font=("Microsoft YaHei", 11, "bold"),
            bg="#27AE60", fg="#FFFFFF",
            activebackground="#1E8449", activeforeground="#FFFFFF",
            border=0, padx=20, pady=5, cursor="hand2",
            command=save_and_close,
        ).pack(side=tk.RIGHT, padx=5)

        tk.Button(
            btn_frame, text="取消",
            font=("Microsoft YaHei", 11),
            bg="#555555", fg="#FFFFFF",
            activebackground="#444444", activeforeground="#FFFFFF",
            border=0, padx=20, pady=5, cursor="hand2",
            command=dialog.destroy,
        ).pack(side=tk.RIGHT, padx=5)

    def _add_setting_row(self, parent, label, key, min_val, max_val):
        row = tk.Frame(parent, bg=parent.cget("bg"))
        row.pack(fill=tk.X, pady=3)

        tk.Label(
            row, text=label,
            font=("Microsoft YaHei", 10),
            bg=parent.cget("bg"), fg="#CCCCCC",
        ).pack(side=tk.LEFT)

        var = tk.IntVar(value=self.timer.settings[key])

        def on_change(*args):
            try:
                val = var.get()
                if min_val <= val <= max_val:
                    self.timer.settings[key] = val
            except Exception:
                pass

        var.trace_add("write", on_change)

        spin = tk.Spinbox(
            row, from_=min_val, to=max_val,
            textvariable=var, width=5,
            font=("Microsoft YaHei", 10),
            bg="#444444", fg="#FFFFFF",
            buttonbackground="#555555", relief=tk.FLAT,
        )
        spin.pack(side=tk.RIGHT)

    # ---------- 快捷键 ----------

    def _bind_shortcuts(self):
        self.root.bind("<space>", lambda e: self._on_start() if not self.timer.is_running else self._on_pause())
        self.root.bind("<r>", lambda e: self._on_reset())
        self.root.bind("<Escape>", lambda e: self._on_reset())

    # ---------- 退出 ----------

    def _on_close(self):
        if self.timer.is_running:
            if not messagebox.askyesno(
                "确认退出",
                "计时器正在运行，确定要退出吗？",
                icon="warning",
            ):
                return
        if self.after_id:
            self.root.after_cancel(self.after_id)
        self.timer.save_settings()
        self.timer.save_history()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def main():
    app = PomodoroApp()
    app.run()


if __name__ == "__main__":
    main()
