
import threading
from socket import *
from customtkinter import *
from queue import Queue


class MainWindow(CTk):
    def __init__(self):
        super().__init__()

        self.geometry('500x350')
        self.title("Chat")

        self.username = 'Artem'
        self.sock = None
        self.message_queue = Queue()

        self.menu_frame = CTkFrame(self, width=30, height=350)
        self.menu_frame.pack_propagate(False)
        self.menu_frame.place(x=0, y=0)

        self.is_show_menu = False
        self.speed_animate_menu = -5

        self.btn = CTkButton(
            self,
            text='▶️',
            command=self.toggle_show_menu,
            width=30
        )
        self.btn.place(x=0, y=0)

        self.chat_field = CTkTextbox(
            self,
            font=('Arial', 14, 'bold'),
            state='disabled'
        )
        self.chat_field.place(x=30, y=0)

        self.message_entry = CTkEntry(
            self,
            placeholder_text='Введіть повідомлення:',
            height=40
        )
        self.message_entry.place(x=30, y=0)

        self.send_button = CTkButton(
            self,
            text='>',
            width=50,
            height=40,
            command=self.send_message
        )

        self.timer_value = StringVar(value="5 сек.")

        self.timer_button = CTkOptionMenu(
            self,
            values=["5 сек.", "10 сек.", "15 сек.", "30 сек.", "60 сек."],
            variable=self.timer_value,
            width=90,
            height=40
        )

        self.destructive_button = CTkButton(
            self,
            text='💣',
            width=45,
            height=40,
            command=self.send_destructive_message
        )

        # Connection
        try:
            self.sock = socket(AF_INET, SOCK_STREAM)
            self.sock.connect(('localhost', 8080))

            hello = (
                f"TEXT@{self.username}@"
                f"[SYSTEM] {self.username} приєднався(лась) до чату!\n"
            )

            self.sock.sendall(hello.encode('utf-8'))

            threading.Thread(
                target=self.recv_message,
                daemon=True
            ).start()

        except Exception as e:
            self.add_message(f"System@Не вдалося підключитися: {e}")

        self.adaptive_ui()
        self.process_queue()

    def toggle_show_menu(self):
        if self.is_show_menu:
            self.is_show_menu = False
            self.speed_animate_menu *= -1
            self.btn.configure(text='▶️')
            self.show_menu()

        else:
            self.is_show_menu = True
            self.speed_animate_menu *= -1
            self.btn.configure(text='◀️')

            self.label = CTkLabel(
                self.menu_frame,
                text='Імʼя'
            )
            self.label.pack(pady=30)

            self.entry = CTkEntry(self.menu_frame)
            self.entry.pack()

            self.show_menu()

    def show_menu(self):
        width = self.menu_frame.winfo_width()

        self.menu_frame.configure(
            width=width + self.speed_animate_menu
        )

        if not self.menu_frame.winfo_exists():
            return

        if self.is_show_menu and width < 200:
            self.after(10, self.show_menu)

        elif not self.is_show_menu and width > 30:
            self.after(10, self.show_menu)

        elif not self.is_show_menu:
            if hasattr(self, 'label'):
                self.label.destroy()
                self.entry.destroy()

    def adaptive_ui(self):
        if not self.winfo_exists():
            return

        width = self.winfo_width()
        height = self.winfo_height()
        menu_width = self.menu_frame.winfo_width()

        self.menu_frame.configure(height=height)

        self.chat_field.place(
            x=menu_width,
            y=0
        )

        self.chat_field.configure(
            width=width - menu_width,
            height=height - 45
        )

        self.timer_button.place(
            x=menu_width,
            y=height - 40
        )

        self.message_entry.place(
            x=menu_width + 95,
            y=height - 40
        )

        self.message_entry.configure(
            width=width - menu_width - 190
        )

        self.destructive_button.place(
            x=width - 95,
            y=height - 40
        )

        self.send_button.place(
            x=width - 50,
            y=height - 40
        )

        self.after(50, self.adaptive_ui)

    def add_message(self, text):
        text = text.strip()

        if not text:
            return

        parts = text.split("@", 2)

        is_destructive = (
            parts[0].startswith("d")
            and parts[0][1:].isdigit()
        )

        if is_destructive:
            seconds = int(parts[0][1:])

            if len(parts) < 3:
                return

            username = parts[1]
            message = parts[2]

        else:
            if len(parts) < 2:
                return

            seconds = None
            username = parts[0]
            message = "@".join(parts[1:])

        self.chat_field.configure(state='normal')

        textbox = self.chat_field._textbox

        start = textbox.index('end-1c')
        tag = f"message_{start.replace('.', '_')}"

        textbox.insert(
            'end',
            f"{username}: {message}\n"
        )

        end = textbox.index('end-1c')

        if is_destructive:
            textbox.tag_add(tag, start, end)

            self.after(
                seconds * 1000,
                lambda: self.destroy_message(tag)
            )

        self.chat_field.configure(state='disabled')

    def destroy_message(self, tag):
        self.chat_field.configure(state='normal')

        textbox = self.chat_field._textbox

        ranges = textbox.tag_ranges(tag)

        if ranges:
            textbox.delete(ranges[0], ranges[1])

        textbox.tag_delete(tag)

        self.chat_field.configure(state='disabled')


    def send_message(self):
        message = self.message_entry.get().strip()

        if message and self.sock:
            data = f"{self.username}@{message}\n"

            try:
                self.sock.sendall(data.encode('utf-8'))
            except Exception as e:
                print(e)

        self.message_entry.delete(0, END)

    def send_destructive_message(self):
        message = self.message_entry.get().strip()

        if message and self.sock:
            seconds = int(
                self.timer_value.get().split()[0]
            )

            data = (
                f"d{seconds}@{self.username}@{message}\n"
            )

            try:
                self.sock.sendall(data.encode('utf-8'))
            except Exception as e:
                print(e)

        self.message_entry.delete(0, END)

    def recv_message(self):
        buffer = ""

        while True:
            try:
                data = self.sock.recv(2048).decode('utf-8')

                if not data:
                    break

                buffer += data

                while '\n' in buffer:
                    message, buffer = buffer.split('\n', 1)

                    if message:
                        self.message_queue.put(message)

            except Exception:
                break

    def process_queue(self):
        while not self.message_queue.empty():
            message = self.message_queue.get()
            self.add_message(message)

        self.after(50, self.process_queue)

    def on_close(self):
        if self.sock:
            self.sock.close()

        self.destroy()


win = MainWindow()
win.protocol("WM_DELETE_WINDOW", win.on_close)
win.mainloop()
