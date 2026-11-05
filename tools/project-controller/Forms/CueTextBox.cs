using System;
using System.Runtime.InteropServices;
using System.Windows.Forms;

namespace Project_Controller.Forms
{
    /// <summary>
    /// 支持 PlaceholderText 的 TextBox。WinForms 原生 TextBox 没有此属性，
    /// 这里通过 Win32 EM_SETCUEBANNER 消息实现（自 Windows XP 起所有 Win32 Edit 控件支持）。
    /// 用法：把 Designer 里的 TextBox 改成 CueTextBox，设置 PlaceholderText 即可。
    /// </summary>
    public class CueTextBox : TextBox
    {
        private const int EM_SETCUEBANNER = 0x1501;

        [DllImport("user32.dll", CharSet = CharSet.Unicode, EntryPoint = "SendMessageW")]
        private static extern IntPtr SendMessage(IntPtr hWnd, int msg, IntPtr wParam, string lParam);

        private string _placeholder = "";

        /// <summary>占位提示文字（控件为空时灰显）。</summary>
        public string PlaceholderText
        {
            get { return _placeholder; }
            set
            {
                _placeholder = value ?? string.Empty;
                ApplyCueBanner();
            }
        }

        protected override void OnHandleCreated(EventArgs e)
        {
            base.OnHandleCreated(e);
            ApplyCueBanner();
        }

        private void ApplyCueBanner()
        {
            if (IsHandleCreated && _placeholder.Length > 0)
            {
                SendMessage(Handle, EM_SETCUEBANNER, IntPtr.Zero, _placeholder);
            }
        }
    }
}
