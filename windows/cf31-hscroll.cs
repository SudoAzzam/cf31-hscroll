// cf31-hscroll for Windows: horizontal scrolling for Interlink (IEI0001)
// touchpads (Panasonic Toughbook CF-31) on the standard Windows PS/2 mouse
// driver.
//
// The pad does edge scrolling in its own firmware and reports both edges as
// the vertical wheel: the right edge one notch at a time (delta 120), the
// bottom edge two notches at a time (delta 240). This tray program watches the
// wheel with a low-level mouse hook, swallows the 2-notch steps and sends a
// horizontal scroll (WM_MOUSEHWHEEL) instead.
//
// Build with the C# compiler that ships with Windows (.NET Framework 4):
//   build.cmd
// Written for C# 5 (the language level of that compiler).
//
// Options:
//   --flip          reverse the sideways direction (also in the tray menu)
//   --threshold N   wheel steps of at least N notches become sideways (default 2)

using System;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: System.Reflection.AssemblyTitle("cf31-hscroll")]
[assembly: System.Reflection.AssemblyDescription("Horizontal scrolling for Interlink (IEI0001) touchpads")]
[assembly: System.Reflection.AssemblyVersion("1.0.0.0")]

namespace Cf31HScroll
{
    static class Native
    {
        public const int WH_MOUSE_LL = 14;
        public const int WM_MOUSEWHEEL = 0x020A;
        public const uint LLMHF_INJECTED = 0x00000001;
        public const uint INPUT_MOUSE = 0;
        public const uint MOUSEEVENTF_HWHEEL = 0x01000;
        public const int WHEEL_DELTA = 120;

        public delegate IntPtr LowLevelMouseProc(int nCode, IntPtr wParam, IntPtr lParam);

        [StructLayout(LayoutKind.Sequential)]
        public struct POINT { public int x; public int y; }

        [StructLayout(LayoutKind.Sequential)]
        public struct MSLLHOOKSTRUCT
        {
            public POINT pt;
            public uint mouseData;
            public uint flags;
            public uint time;
            public IntPtr dwExtraInfo;
        }

        [StructLayout(LayoutKind.Sequential)]
        public struct MOUSEINPUT
        {
            public int dx;
            public int dy;
            public uint mouseData;
            public uint dwFlags;
            public uint time;
            public IntPtr dwExtraInfo;
        }

        // INPUT is a type field plus a union; MOUSEINPUT is the largest member,
        // so this layout has the right size on both 32- and 64-bit Windows.
        [StructLayout(LayoutKind.Sequential)]
        public struct INPUT
        {
            public uint type;
            public MOUSEINPUT mi;
        }

        [DllImport("user32.dll", SetLastError = true)]
        public static extern IntPtr SetWindowsHookEx(int idHook, LowLevelMouseProc lpfn, IntPtr hMod, uint dwThreadId);

        [DllImport("user32.dll", SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        public static extern bool UnhookWindowsHookEx(IntPtr hhk);

        [DllImport("user32.dll")]
        public static extern IntPtr CallNextHookEx(IntPtr hhk, int nCode, IntPtr wParam, IntPtr lParam);

        [DllImport("user32.dll", SetLastError = true)]
        public static extern uint SendInput(uint nInputs, INPUT[] pInputs, int cbSize);

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
        public static extern IntPtr GetModuleHandle(string lpModuleName);
    }

    class TrayApp : ApplicationContext
    {
        const string RegKey = @"Software\cf31-hscroll";

        readonly Native.LowLevelMouseProc hookProc; // kept alive: the hook calls it
        readonly IntPtr hook;
        readonly Control invoker;                   // posts work back to this thread
        readonly NotifyIcon tray;
        readonly MenuItem flipItem;
        readonly MenuItem pauseItem;
        readonly int thresholdDelta;
        bool flip;
        bool paused;
        LogForm logForm;

        public TrayApp(bool flipArg, int thresholdNotches)
        {
            thresholdDelta = thresholdNotches * Native.WHEEL_DELTA;
            flip = flipArg || ReadFlip();

            invoker = new Control();
            IntPtr forceHandle = invoker.Handle; // creates the window handle BeginInvoke needs
            GC.KeepAlive(forceHandle);

            flipItem = new MenuItem("Reverse sideways direction", OnFlip);
            flipItem.Checked = flip;
            pauseItem = new MenuItem("Pause", OnPause);
            MenuItem title = new MenuItem("cf31-hscroll");
            title.Enabled = false;

            tray = new NotifyIcon();
            tray.Icon = SystemIcons.Application;
            tray.Text = "cf31-hscroll: bottom edge scrolls sideways";
            tray.ContextMenu = new ContextMenu(new MenuItem[] {
                title,
                new MenuItem("-"),
                flipItem,
                pauseItem,
                new MenuItem("Show wheel log", OnShowLog),
                new MenuItem("-"),
                new MenuItem("Exit", OnExit)
            });
            tray.DoubleClick += OnShowLog;
            tray.Visible = true;

            hookProc = HookCallback;
            hook = Native.SetWindowsHookEx(Native.WH_MOUSE_LL, hookProc, Native.GetModuleHandle(null), 0);
            if (hook == IntPtr.Zero)
            {
                int err = Marshal.GetLastWin32Error();
                tray.Visible = false;
                MessageBox.Show("Could not install the mouse hook (error " + err + ").",
                    "cf31-hscroll", MessageBoxButtons.OK, MessageBoxIcon.Error);
                throw new InvalidOperationException("SetWindowsHookEx failed: " + err);
            }
        }

        IntPtr HookCallback(int nCode, IntPtr wParam, IntPtr lParam)
        {
            if (nCode >= 0 && wParam.ToInt64() == Native.WM_MOUSEWHEEL)
            {
                Native.MSLLHOOKSTRUCT info = (Native.MSLLHOOKSTRUCT)Marshal.PtrToStructure(
                    lParam, typeof(Native.MSLLHOOKSTRUCT));
                if ((info.flags & Native.LLMHF_INJECTED) == 0)
                {
                    int delta = (short)((info.mouseData >> 16) & 0xFFFF);
                    if (!paused && Math.Abs(delta) >= thresholdDelta)
                    {
                        // Finger left along the bottom edge = wheel up (+240).
                        // Wheel up maps to scroll left = negative WM_MOUSEHWHEEL.
                        int dir = delta > 0 ? -1 : 1;
                        if (flip) dir = -dir;
                        int h = dir * Native.WHEEL_DELTA;
                        invoker.BeginInvoke(new Action<int>(SendHWheel), h);
                        Log(delta, "sideways " + (h < 0 ? "left" : "right"));
                        return (IntPtr)1; // swallow the vertical scroll
                    }
                    Log(delta, paused ? "passed (paused)" : "passed (vertical)");
                }
            }
            return Native.CallNextHookEx(IntPtr.Zero, nCode, wParam, lParam);
        }

        static void SendHWheel(int amount)
        {
            Native.INPUT[] input = new Native.INPUT[1];
            input[0].type = Native.INPUT_MOUSE;
            input[0].mi.mouseData = unchecked((uint)amount);
            input[0].mi.dwFlags = Native.MOUSEEVENTF_HWHEEL;
            Native.SendInput(1, input, Marshal.SizeOf(typeof(Native.INPUT)));
        }

        void Log(int delta, string what)
        {
            LogForm f = logForm;
            if (f == null || !f.Visible) return;
            string line = DateTime.Now.ToString("HH:mm:ss.fff") + "  wheel "
                + (delta > 0 ? "+" : "") + delta + "  -> " + what;
            invoker.BeginInvoke(new Action<string>(f.Add), line);
        }

        void OnFlip(object sender, EventArgs e)
        {
            flip = !flip;
            flipItem.Checked = flip;
            WriteFlip(flip);
        }

        void OnPause(object sender, EventArgs e)
        {
            paused = !paused;
            pauseItem.Checked = paused;
            tray.Text = paused ? "cf31-hscroll: paused" : "cf31-hscroll: bottom edge scrolls sideways";
        }

        void OnShowLog(object sender, EventArgs e)
        {
            if (logForm == null || logForm.IsDisposed) logForm = new LogForm();
            logForm.Show();
            logForm.Activate();
        }

        void OnExit(object sender, EventArgs e)
        {
            ExitThread();
        }

        protected override void ExitThreadCore()
        {
            Native.UnhookWindowsHookEx(hook);
            tray.Visible = false;
            tray.Dispose();
            if (logForm != null && !logForm.IsDisposed) logForm.Close();
            base.ExitThreadCore();
        }

        static bool ReadFlip()
        {
            using (RegistryKey k = Registry.CurrentUser.OpenSubKey(RegKey))
            {
                if (k == null) return false;
                object v = k.GetValue("Flip");
                return v is int && (int)v != 0;
            }
        }

        static void WriteFlip(bool value)
        {
            using (RegistryKey k = Registry.CurrentUser.CreateSubKey(RegKey))
            {
                k.SetValue("Flip", value ? 1 : 0, RegistryValueKind.DWord);
            }
        }
    }

    // Shows every wheel step the hook sees, to check what a pad sends:
    // on a CF-31 the right edge gives +-120 and the bottom edge +-240.
    class LogForm : Form
    {
        readonly TextBox box;

        public LogForm()
        {
            Text = "cf31-hscroll - wheel log";
            Width = 520;
            Height = 400;
            box = new TextBox();
            box.Multiline = true;
            box.ReadOnly = true;
            box.ScrollBars = ScrollBars.Vertical;
            box.Dock = DockStyle.Fill;
            box.Font = new Font(FontFamily.GenericMonospace, 9f);
            box.Text = "Slide along each edge of the touchpad. Right edge should show +-120,"
                + Environment.NewLine + "bottom edge +-240." + Environment.NewLine + Environment.NewLine;
            Controls.Add(box);
        }

        public void Add(string line)
        {
            if (IsDisposed) return;
            if (box.TextLength > 20000) box.Text = box.Text.Substring(10000);
            box.AppendText(line + Environment.NewLine);
        }

        protected override void OnFormClosing(FormClosingEventArgs e)
        {
            // Closing the window only hides it; the program keeps running in the tray.
            if (e.CloseReason == CloseReason.UserClosing)
            {
                e.Cancel = true;
                Hide();
                return;
            }
            base.OnFormClosing(e);
        }
    }

    static class Program
    {
        [STAThread]
        static int Main(string[] args)
        {
            bool flip = false;
            int threshold = 2;
            for (int i = 0; i < args.Length; i++)
            {
                string a = args[i].ToLowerInvariant();
                if (a == "--flip") flip = true;
                else if (a == "--threshold" && i + 1 < args.Length && int.TryParse(args[i + 1], out threshold)) i++;
                else
                {
                    MessageBox.Show("Usage: cf31-hscroll.exe [--flip] [--threshold N]", "cf31-hscroll");
                    return 1;
                }
            }
            if (threshold < 2) threshold = 2; // 1 would turn every scroll sideways

            bool firstInstance;
            using (Mutex m = new Mutex(true, @"Local\cf31-hscroll", out firstInstance))
            {
                if (!firstInstance) return 0; // already running
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                TrayApp app;
                try
                {
                    app = new TrayApp(flip, threshold);
                }
                catch (InvalidOperationException)
                {
                    return 1; // hook failed; the user was already told
                }
                Application.Run(app);
            }
            return 0;
        }
    }
}
