"""Tkinter + Pygame GUI for the PlusMinus AI Game."""

from pathlib import Path
import random
import tkinter as tk
from typing import Dict, List, Optional

from src.ai_engine import compute_search_depth, find_best_move, is_game_over

try:
    from pygame import mixer

    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False


ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
IMAGES_DIR = ASSETS_DIR / "images"
AUDIO_DIR = ASSETS_DIR / "audio"

FONT_FAMILY = "Helvetica"


class SoundManager:
    """Graceful wrapper around pygame.mixer that degrades safely if audio files are absent."""

    def __init__(self) -> None:
        self.enabled = False
        self.muted = False
        self._sounds: Dict[str, object] = {}

        if not PYGAME_AVAILABLE:
            return

        try:
            mixer.init()
            self.enabled = True
        except Exception:
            self.enabled = False
            return

        sound_files = {
            "bonus": "game-bonus.mp3",
            "opening": "game_openning.mp3",
            "game_over": "game_over.wav",
            "win": "game_win.wav",
        }
        for key, filename in sound_files.items():
            path = AUDIO_DIR / filename
            if path.exists():
                try:
                    self._sounds[key] = mixer.Sound(str(path))
                except Exception:
                    pass

    def play(self, key: str) -> None:
        if self.enabled and not self.muted and key in self._sounds:
            self._sounds[key].play()

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        return self.muted


class PlusMinusApp:
    """Main Tkinter application for PlusMinus."""

    def __init__(
        self,
        root: tk.Tk,
        board_size: int = 9,
        min_value: int = -50,
        max_value: int = 55,
    ) -> None:
        self.root = root
        self.board_size = board_size
        self.min_value = min_value
        self.max_value = max_value

        self.root.title("PlusMinus — Adversarial AI Game")
        self._configure_window_size()
        self.root.configure(bg="#1e272e")

        self.sound = SoundManager()

        # Game state
        self.difficulty: str = ""
        self.depth: int = 0
        self.current_player: str = ""
        self.score_selected: bool = False
        self.game_started: bool = False
        self.game_finished: bool = False

        self.score_array: List[int] = []
        self.subtraction_array: List[int] = []
        self.selected: List[bool] = []
        self.selected_sub: List[bool] = []

        self.ai_score: int = 0
        self.p1_score: int = 0
        self.p2_score: int = 0

        self.score_buttons: List[tk.Button] = []
        self.subtraction_buttons: List[tk.Button] = []

        # Asset references (must stay referenced on self to prevent GC)
        self.bg_image: Optional[tk.PhotoImage] = None
        self.sound_icon: Optional[tk.PhotoImage] = None
        self.mute_icon: Optional[tk.PhotoImage] = None
        self.hint_icon: Optional[tk.PhotoImage] = None

        self._load_images()
        self._build_base_ui()
        self._reset_game_state()
        self.sound.play("opening")

    def _configure_window_size(self) -> None:
        try:
            self.root.state("zoomed")
        except tk.TclError:
            self.root.geometry("1200x720")

    def _load_images(self) -> None:
        bg_path = IMAGES_DIR / "back.png"
        if bg_path.exists():
            try:
                self.bg_image = tk.PhotoImage(file=str(bg_path))
            except tk.TclError:
                self.bg_image = None

        for attr, filename, scale in [
            ("sound_icon", "sound_on.png", 18),
            ("mute_icon", "sound_off.png", 18),
            ("hint_icon", "lightbulb.png", 17),
        ]:
            path = IMAGES_DIR / filename
            if path.exists():
                try:
                    setattr(self, attr, tk.PhotoImage(file=str(path)).subsample(scale))
                except tk.TclError:
                    setattr(self, attr, None)

    def _build_base_ui(self) -> None:
        self.canvas = tk.Canvas(self.root, bg="#1e272e", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        if self.bg_image is not None:
            self.canvas.create_image(0, 0, image=self.bg_image, anchor="nw")

        # Top HUD
        self.player_label = tk.Label(
            self.root,
            text="Current Player: —",
            bg="#f8f9fa",
            fg="#2d3436",
            font=(FONT_FAMILY, 13, "bold"),
            padx=12,
            pady=6,
            bd=1,
            relief="solid",
        )
        self.player_label.place(relx=0.02, rely=0.08, anchor="w")

        self.difficulty_label = tk.Label(
            self.root,
            text="Level: Not Selected",
            bg="#f8f9fa",
            fg="#2d3436",
            font=(FONT_FAMILY, 13, "bold"),
            padx=12,
            pady=6,
            bd=1,
            relief="solid",
        )
        self.difficulty_label.place(relx=0.25, rely=0.08, anchor="w")

        # Scoreboard
        self.p1_score_label = tk.Label(
            self.root,
            bg="#f9ca24",
            fg="#2d3436",
            font=(FONT_FAMILY, 14, "bold"),
            padx=14,
            pady=12,
            bd=1,
            relief="solid",
        )
        self.p1_score_label.place(relx=0.02, rely=0.21, anchor="w")

        self.p2_score_label = tk.Label(
            self.root,
            bg="#f0932b",
            fg="white",
            font=(FONT_FAMILY, 14, "bold"),
            padx=14,
            pady=12,
            bd=1,
            relief="solid",
        )
        self.p2_score_label.place(relx=0.19, rely=0.21, anchor="w")

        self.ai_score_label = tk.Label(
            self.root,
            bg="#6ab04c",
            fg="white",
            font=(FONT_FAMILY, 14, "bold"),
            padx=14,
            pady=12,
            bd=1,
            relief="solid",
        )
        self.ai_score_label.place(relx=0.36, rely=0.21, anchor="w")

        # Top-right utility buttons
        if self.sound_icon is not None:
            self.sound_button = tk.Button(
                self.root,
                image=self.sound_icon,
                command=self._toggle_sound,
                bg="#2d3436",
            )
        else:
            self.sound_button = tk.Button(
                self.root,
                text="Sound: ON",
                command=self._toggle_sound,
                bg="#2d3436",
                fg="white",
                font=(FONT_FAMILY, 11, "bold"),
                padx=10,
                pady=6,
            )
        self.sound_button.place(relx=0.98, rely=0.06, anchor="ne")

        if self.hint_icon is not None:
            self.hint_button = tk.Button(
                self.root,
                image=self.hint_icon,
                command=self._show_hint,
                bg="#0984e3",
            )
        else:
            self.hint_button = tk.Button(
                self.root,
                text="Hint",
                command=self._show_hint,
                bg="#0984e3",
                fg="white",
                font=(FONT_FAMILY, 11, "bold"),
                padx=12,
                pady=6,
            )
        self.hint_button.place(relx=0.89, rely=0.06, anchor="ne")

        self.restart_button = tk.Button(
            self.root,
            text="New Game",
            command=self._reset_game_state,
            bg="#6c5ce7",
            fg="white",
            font=(FONT_FAMILY, 11, "bold"),
            padx=10,
            pady=6,
        )
        self.restart_button.place(relx=0.80, rely=0.06, anchor="ne")

        # Dynamic containers
        self.hint_label = tk.Label(
            self.root,
            text="",
            bg="#f8f9fa",
            fg="#2d3436",
            font=(FONT_FAMILY, 12, "bold"),
            padx=12,
            pady=6,
            bd=1,
            relief="solid",
        )
        self.status_banner = tk.Label(
            self.root,
            text="",
            bg="#dfe6e9",
            fg="#2d3436",
            font=(FONT_FAMILY, 12, "bold"),
            padx=12,
            pady=6,
            bd=1,
            relief="solid",
        )
        self.setup_frame = tk.Frame(self.root, bg="#2d3436", bd=2, relief="ridge", padx=25, pady=20)
        self.board_frame = tk.Frame(self.root, bg="#1e272e")
        self.game_over_label = tk.Label(
            self.root,
            bg="#f8f9fa",
            fg="#2d3436",
            font=(FONT_FAMILY, 18, "bold"),
            padx=40,
            pady=24,
            bd=2,
            relief="solid",
        )

    def _reset_game_state(self) -> None:
        self.difficulty = ""
        self.depth = 0
        self.current_player = ""
        self.score_selected = False
        self.game_started = False
        self.game_finished = False

        self.score_array = [
            random.randint(self.min_value, self.max_value)
            for _ in range(self.board_size)
        ]
        self.subtraction_array = [
            random.randint(self.min_value, self.max_value)
            for _ in range(self.board_size)
        ]
        self.selected = [False] * self.board_size
        self.selected_sub = [False] * self.board_size

        self.ai_score = 0
        self.p1_score = 0
        self.p2_score = 0

        self.hint_label.place_forget()
        self.status_banner.place_forget()
        self.game_over_label.place_forget()
        self.board_frame.place_forget()

        for widget in self.board_frame.winfo_children():
            widget.destroy()
        self.score_buttons.clear()
        self.subtraction_buttons.clear()

        self.player_label.config(text="Current Player: —")
        self.difficulty_label.config(text="Level: Not Selected")
        self._update_scores()
        self._build_setup_panel()

    def _build_setup_panel(self) -> None:
        for widget in self.setup_frame.winfo_children():
            widget.destroy()

        tk.Label(
            self.setup_frame,
            text="1. Select Difficulty",
            bg="#2d3436",
            fg="white",
            font=(FONT_FAMILY, 14, "bold"),
        ).pack(pady=(0, 10))

        diff_row = tk.Frame(self.setup_frame, bg="#2d3436")
        diff_row.pack(pady=(0, 20))
        for label, color in [
            ("Easy", "#27ae60"),
            ("Medium", "#f39c12"),
            ("Hard", "#e74c3c"),
        ]:
            tk.Button(
                diff_row,
                text=label,
                bg=color,
                fg="white",
                font=(FONT_FAMILY, 12, "bold"),
                width=10,
                pady=6,
                command=lambda lvl=label: self._select_difficulty(lvl),
            ).pack(side="left", padx=8)

        tk.Label(
            self.setup_frame,
            text="2. Select First Player",
            bg="#2d3436",
            fg="white",
            font=(FONT_FAMILY, 14, "bold"),
        ).pack(pady=(0, 10))

        player_row = tk.Frame(self.setup_frame, bg="#2d3436")
        player_row.pack()
        for label, color in [
            ("Player 1", "#27ae60"),
            ("Player 2", "#f39c12"),
            ("AI", "#e74c3c"),
        ]:
            tk.Button(
                player_row,
                text=label,
                bg=color,
                fg="white",
                font=(FONT_FAMILY, 12, "bold"),
                width=10,
                pady=6,
                command=lambda p=label: self._select_first_player(p),
            ).pack(side="left", padx=8)

        self.setup_frame.place(relx=0.5, rely=0.56, anchor="center")

    def _select_difficulty(self, level: str) -> None:
        self.difficulty = level
        self.depth = compute_search_depth(level, len(self.score_array))
        self.difficulty_label.config(text=f"Level: {level} (Depth {self.depth})")

    def _select_first_player(self, player: str) -> None:
        if not self.difficulty:
            self.status_banner.config(text="Please select a difficulty level first.")
            self.status_banner.place(relx=0.5, rely=0.33, anchor="center")
            return

        self.setup_frame.place_forget()
        self.game_started = True
        self._build_board()

        if player == "Player 1":
            self._start_human_turn("Player 1")
        elif player == "Player 2":
            self._start_human_turn("Player 2")
        else:
            self.current_player = "AI"
            self.player_label.config(text="Current Player: AI")
            self.status_banner.config(text="AI is thinking...")
            self.status_banner.place(relx=0.5, rely=0.33, anchor="center")
            self.root.after(600, self._run_ai_turn)

    def _build_board(self) -> None:
        # Addition row
        tk.Label(
            self.board_frame,
            text="Score Array (Adds to your score)",
            bg="#2ed573",
            fg="#1e272e",
            font=(FONT_FAMILY, 13, "bold"),
            padx=12,
            pady=6,
            bd=1,
            relief="solid",
        ).pack(anchor="w", pady=(0, 8))

        add_row = tk.Frame(self.board_frame, bg="#1e272e")
        add_row.pack(pady=(0, 24))
        for i, val in enumerate(self.score_array):
            btn = tk.Button(
                add_row,
                text=str(val),
                bg="#2ed573",
                fg="#1e272e",
                font=(FONT_FAMILY, 13, "bold"),
                width=5,
                pady=8,
                bd=1,
                relief="solid",
                command=lambda idx=i: self._on_score_click(idx),
            )
            btn.pack(side="left", padx=6)
            self.score_buttons.append(btn)

        # Subtraction row
        tk.Label(
            self.board_frame,
            text="Subtraction Array (Subtracts from opponents)",
            bg="#ff4757",
            fg="white",
            font=(FONT_FAMILY, 13, "bold"),
            padx=12,
            pady=6,
            bd=1,
            relief="solid",
        ).pack(anchor="w", pady=(0, 8))

        sub_row = tk.Frame(self.board_frame, bg="#1e272e")
        sub_row.pack()
        for i, val in enumerate(self.subtraction_array):
            btn = tk.Button(
                sub_row,
                text=str(val),
                bg="#ff4757",
                fg="white",
                font=(FONT_FAMILY, 13, "bold"),
                width=5,
                pady=8,
                bd=1,
                relief="solid",
                command=lambda idx=i: self._on_subtraction_click(idx),
            )
            btn.pack(side="left", padx=6)
            self.subtraction_buttons.append(btn)

        self.board_frame.place(relx=0.5, rely=0.58, anchor="center")

    def _update_scores(self) -> None:
        self.p1_score_label.config(text=f"Player 1: {self.p1_score}")
        self.p2_score_label.config(text=f"Player 2: {self.p2_score}")
        self.ai_score_label.config(text=f"AI: {self.ai_score}")

    def _refresh_buttons(self) -> None:
        for i, btn in enumerate(self.score_buttons):
            if self.selected[i]:
                btn.config(state=tk.DISABLED, bg="#636e72", disabledforeground="#b2bec3")
            else:
                btn.config(state=tk.NORMAL, bg="#2ed573")

        for i, btn in enumerate(self.subtraction_buttons):
            if self.selected_sub[i]:
                btn.config(state=tk.DISABLED, bg="#636e72", disabledforeground="#b2bec3")
            else:
                btn.config(state=tk.NORMAL, bg="#ff4757")

    def _start_human_turn(self, player: str) -> None:
        self.current_player = player
        self.score_selected = False
        self.player_label.config(text=f"Current Player: {player}")
        self.hint_label.place_forget()
        self.status_banner.config(text=f"{player}: Step 1 — Pick a number from the Score Array.")
        self.status_banner.place(relx=0.5, rely=0.33, anchor="center")

    def _on_score_click(self, index: int) -> None:
        if (
            self.game_finished
            or self.current_player == "AI"
            or self.score_selected
            or self.selected[index]
        ):
            return

        self.selected[index] = True
        value = self.score_array[index]
        if self.current_player == "Player 1":
            self.p1_score += value
        else:
            self.p2_score += value

        self.score_selected = True
        self._update_scores()
        self._refresh_buttons()
        self.status_banner.config(
            text=f"{self.current_player}: Step 2 — Pick a number from the Subtraction Array."
        )

    def _on_subtraction_click(self, index: int) -> None:
        if (
            self.game_finished
            or self.current_player == "AI"
            or not self.score_selected
            or self.selected_sub[index]
        ):
            return

        self.score_selected = False
        self.selected_sub[index] = True
        value = self.subtraction_array[index]

        if self.current_player == "Player 1":
            self.p2_score -= value
            self.ai_score -= value
        else:
            self.p1_score -= value
            self.ai_score -= value

        self._update_scores()
        self._refresh_buttons()
        self.sound.play("bonus")

        if is_game_over(self.selected_sub):
            self._finish_game()
            return

        if self.current_player == "Player 1":
            self._start_human_turn("Player 2")
        else:
            self.current_player = "AI"
            self.player_label.config(text="Current Player: AI")
            self.hint_label.place_forget()
            self.status_banner.config(text="AI is evaluating moves...")
            self.root.after(600, self._run_ai_turn)

    def _run_ai_turn(self) -> None:
        if self.game_finished:
            return

        best_add = find_best_move(
            self.depth,
            0,
            self.score_array,
            self.selected,
            self.ai_score,
            self.p1_score,
            self.p2_score,
            mode="add",
        )
        best_sub = find_best_move(
            self.depth,
            0,
            self.subtraction_array,
            self.selected_sub,
            self.ai_score,
            self.p1_score,
            self.p2_score,
            mode="subtract",
        )

        if best_add is None or best_sub is None:
            self._finish_game()
            return

        self.selected[best_add] = True
        self.selected_sub[best_sub] = True

        add_val = self.score_array[best_add]
        sub_val = self.subtraction_array[best_sub]

        self.ai_score += add_val
        self.p1_score -= sub_val
        self.p2_score -= sub_val

        self._update_scores()
        self._refresh_buttons()
        self.sound.play("bonus")

        if is_game_over(self.selected_sub):
            self._finish_game()
        else:
            self._start_human_turn("Player 1")
            self.status_banner.config(
                text=f"AI picked +{add_val} and subtracted {sub_val}. Player 1's turn!"
            )

    def _show_hint(self) -> None:
        if (
            not self.game_started
            or self.game_finished
            or self.current_player not in ("Player 1", "Player 2")
        ):
            return

        player_idx = 1 if self.current_player == "Player 1" else 2
        best_add = find_best_move(
            self.depth,
            player_idx,
            self.score_array,
            self.selected,
            self.ai_score,
            self.p1_score,
            self.p2_score,
            mode="add",
        )
        best_sub = find_best_move(
            self.depth,
            player_idx,
            self.subtraction_array,
            self.selected_sub,
            self.ai_score,
            self.p1_score,
            self.p2_score,
            mode="subtract",
        )

        if best_add is not None and best_sub is not None:
            self.hint_label.config(
                text=(
                    f"Suggested for {self.current_player}\n"
                    f"Score: {self.score_array[best_add]} | "
                    f"Subtraction: {self.subtraction_array[best_sub]}"
                )
            )
            self.hint_label.place(relx=0.86, rely=0.20, anchor="center")

    def _toggle_sound(self) -> None:
        muted = self.sound.toggle_mute()
        if self.sound_icon is not None and self.mute_icon is not None:
            self.sound_button.config(image=self.mute_icon if muted else self.sound_icon)
        else:
            self.sound_button.config(text="Sound: OFF" if muted else "Sound: ON")

    def _finish_game(self) -> None:
        self.game_finished = True
        self.hint_label.place_forget()

        if self.ai_score > self.p1_score and self.ai_score > self.p2_score:
            result = f"AI WINS!\n(AI: {self.ai_score} | P1: {self.p1_score} | P2: {self.p2_score})"
            self.sound.play("game_over")
        elif self.p1_score > self.ai_score and self.p1_score > self.p2_score:
            result = f"PLAYER 1 WINS!\n(P1: {self.p1_score} | P2: {self.p2_score} | AI: {self.ai_score})"
            self.sound.play("win")
        elif self.p2_score > self.ai_score and self.p2_score > self.p1_score:
            result = f"PLAYER 2 WINS!\n(P2: {self.p2_score} | P1: {self.p1_score} | AI: {self.ai_score})"
            self.sound.play("win")
        else:
            result = f"IT'S A TIE!\n(P1: {self.p1_score} | P2: {self.p2_score} | AI: {self.ai_score})"
            self.sound.play("win")

        self.game_over_label.config(text=result)
        self.game_over_label.place(relx=0.5, rely=0.52, anchor="center")
        self.status_banner.config(text="Game Over — Click 'New Game' to play again.")


def launch_app() -> None:
    root = tk.Tk()
    PlusMinusApp(root)
    root.mainloop()