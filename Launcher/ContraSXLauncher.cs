// Generals SX (Contra X Beta 2 on TheSuperHackers) - own launcher for Contra X Beta 2 on the TheSuperHackers engine.
// Replaces Contra_Launcher.exe (behaviour: Contra_S\Docs\Contra_launcher_features.md, design: Launcher_design.md).
// Build: Contra_S\Launcher\build.bat (csc from .NET 4, C# 5, WinForms, no external libraries).
// No hooks: it only renames Contra parts .ctr <-> .big, copies generals.ctr -> generals.exe, edits Options.ini and starts the game.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;

[assembly: System.Reflection.AssemblyTitle("Generals SX")]
[assembly: System.Reflection.AssemblyProduct("Generals SX")]
[assembly: System.Reflection.AssemblyVersion("1.2.1.0")]

namespace ContraSXModern
{
	// ------------------------------------------------------------------------------------------------
	// Design tokens + DPI scaling (Docs\Launcher_design.md). Every font and pixel goes through Theme.S.
	// Shape: straight edges and hairlines, structure by alignment. Colours are named by what they mean.
	// ------------------------------------------------------------------------------------------------
	static class Theme
	{
		public static readonly Color Surface = Hex("#232829");		// pages
		public static readonly Color Rail = Hex("#1A1E1F");			// navigation, popups
		public static readonly Color Field = Hex("#2F3637");		// controls
		public static readonly Color FieldHover = Hex("#3A4344");
		public static readonly Color Line = Hex("#363E3F");
		public static readonly Color LineStrong = Hex("#616C6C");
		public static readonly Color Ink = Hex("#E9EBE6");
		public static readonly Color Muted = Hex("#A5ADA8");
		public static readonly Color Dim = Hex("#6E7773");			// disabled only
		public static readonly Color Accent = Hex("#A3B87A");		// current value, selection marks
		public static readonly Color Selected = Hex("#4D5C39");		// selected segment
		public static readonly Color Action = Hex("#7F9454");		// launch button, switch that is on
		public static readonly Color ActionHover = Hex("#90A663");
		public static readonly Color ActionDown = Hex("#6D8047");
		public static readonly Color OnAction = Hex("#14180F");
		public static readonly Color Warning = Hex("#D8AB58");
		public static readonly Color Error = Hex("#E08068");

		public static float Scale = 1.0f;
		public static Font Title, Number, Brand, Launch, Body, Strong, Small;

		static readonly string DisplayFace = FontExists("Bahnschrift") ? "Bahnschrift" : "Segoe UI";

		static Theme() { InitScale(1.0f); }

		public static void InitScale(float scale)
		{
			Scale = Math.Max(0.75f, Math.Min(3.0f, scale));
			Title = Px(DisplayFace, 25f, FontStyle.Regular);
			Number = Px(DisplayFace, 38f, FontStyle.Regular);
			Brand = Px(DisplayFace, 19f, FontStyle.Regular);
			Launch = Px("Segoe UI Semibold", 16f, FontStyle.Regular);
			Body = Px("Segoe UI", 14f, FontStyle.Regular);
			Strong = Px("Segoe UI Semibold", 14f, FontStyle.Regular);
			Small = Px("Segoe UI", 12.5f, FontStyle.Regular);
		}

		static Font Px(string face, float size, FontStyle style) { return new Font(face, size * Scale, style, GraphicsUnit.Pixel); }
		public static int S(int px) { return (int)Math.Round(px * Scale); }
		public static Rectangle R(int x, int y, int w, int h) { int l = S(x), t = S(y); return new Rectangle(l, t, S(x + w) - l, S(y + h) - t); }
		/// Width of a hairline: 1 px, 2 px on 200% displays.
		public static int Hair { get { return Math.Max(1, (int)(Scale + 0.25f)); } }

		static Color Hex(string s) { return ColorTranslator.FromHtml(s); }

		static bool FontExists(string name)
		{
			using (InstalledFontCollection fonts = new InstalledFontCollection())
				return fonts.Families.Any(f => f.Name == name);
		}

		public const TextFormatFlags Left = TextFormatFlags.Left | TextFormatFlags.VerticalCenter | TextFormatFlags.SingleLine | TextFormatFlags.EndEllipsis;
		public const TextFormatFlags Center = TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.SingleLine | TextFormatFlags.EndEllipsis;
		public const TextFormatFlags Right = TextFormatFlags.Right | TextFormatFlags.VerticalCenter | TextFormatFlags.SingleLine;

		public static void Text(Graphics g, string s, Font f, Color c, Rectangle r, TextFormatFlags flags)
		{
			if (!string.IsNullOrEmpty(s)) TextRenderer.DrawText(g, s, f, r, c, flags | TextFormatFlags.NoPadding | TextFormatFlags.NoPrefix);
		}

		public static void Fill(Graphics g, Color c, Rectangle r) { using (SolidBrush b = new SolidBrush(c)) g.FillRectangle(b, r); }
		public static void Fill(Graphics g, Color c, int x, int y, int w, int h) { Fill(g, c, new Rectangle(x, y, w, h)); }

		/// Outline drawn inside the rectangle.
		public static void Frame(Graphics g, Color c, Rectangle r, int t)
		{
			Fill(g, c, r.X, r.Y, r.Width, t); Fill(g, c, r.X, r.Bottom - t, r.Width, t);
			Fill(g, c, r.X, r.Y + t, t, r.Height - 2 * t); Fill(g, c, r.Right - t, r.Y + t, t, r.Height - 2 * t);
		}

		public static Bitmap Scaled(Bitmap b, int w, int h)
		{
			if (b == null) return null;
			Bitmap o = new Bitmap(w, h, PixelFormat.Format32bppPArgb);
			using (Graphics g = Graphics.FromImage(o))
			{
				g.InterpolationMode = InterpolationMode.HighQualityBicubic;
				g.PixelOffsetMode = PixelOffsetMode.Half;
				g.DrawImage(b, new Rectangle(0, 0, w, h));
			}
			return o;
		}

		public static Bitmap Picture(string resource)
		{
			try
			{
				using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream(resource))
					if (s != null)
						using (Bitmap b = new Bitmap(s))
							return Scaled(b, b.Width, b.Height);	// decoded once, in the format GDI+ draws fastest
			}
			catch (Exception) { }
			return null;
		}
	}

	// ------------------------------------------------------------------------------------------------
	// Controls
	// ------------------------------------------------------------------------------------------------
	class Widget : Control
	{
		protected bool Hover, Down;

		public Widget()
		{
			SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.ResizeRedraw | ControlStyles.Selectable, true);
			SetStyle(ControlStyles.StandardDoubleClick, false);
			BackColor = Theme.Surface;
			TabStop = true;
		}

		protected override void OnMouseEnter(EventArgs e) { Hover = true; Invalidate(); base.OnMouseEnter(e); }
		protected override void OnMouseLeave(EventArgs e) { Hover = false; Invalidate(); base.OnMouseLeave(e); }
		protected override void OnMouseDown(MouseEventArgs e)
		{
			if (e.Button == MouseButtons.Left) { Down = true; if (TabStop) Focus(); Invalidate(); }
			base.OnMouseDown(e);
		}
		protected override void OnMouseUp(MouseEventArgs e) { Down = false; Invalidate(); base.OnMouseUp(e); }
		protected override void OnEnabledChanged(EventArgs e) { Hover = Down = false; Invalidate(); base.OnEnabledChanged(e); }
		protected override void OnGotFocus(EventArgs e) { Invalidate(); base.OnGotFocus(e); }
		protected override void OnLostFocus(EventArgs e) { Down = false; Invalidate(); base.OnLostFocus(e); }
		protected override bool IsInputKey(Keys k)
		{
			k &= Keys.KeyCode;
			return k == Keys.Left || k == Keys.Right || k == Keys.Up || k == Keys.Down || base.IsInputKey(k);
		}

		/// Shown only when the user moves with the keyboard.
		protected void FocusRing(Graphics g, Rectangle r)
		{
			if (Focused && ShowFocusCues) Theme.Frame(g, Theme.Ink, r, Theme.Hair);
		}
	}

	/// Static text, one line or wrapped.
	class TextLine : Widget
	{
		Color color = Theme.Muted;
		public bool Wrap, AlignRight, Middle;
		public TextLine(Font font, Color c) { Font = font; color = c; TabStop = false; SetStyle(ControlStyles.Selectable, false); }
		public void Show(string text, Color c) { if (Text == text && color == c) return; Text = text; color = c; Invalidate(); }
		protected override void OnTextChanged(EventArgs e) { Invalidate(); base.OnTextChanged(e); }
		protected override void OnPaint(PaintEventArgs e)
		{
			Rectangle r = ClientRectangle;
			TextFormatFlags wrap = TextFormatFlags.WordBreak | TextFormatFlags.NoPrefix | TextFormatFlags.NoPadding;
			if (Middle) r.Y = Math.Max(0, (Height - TextRenderer.MeasureText(e.Graphics, Text, Font, new Size(Width, Height), wrap).Height) / 2);
			Theme.Text(e.Graphics, Text, Font, color, r, Wrap ? wrap : AlignRight ? Theme.Right : Theme.Left);
		}
	}

	class PushButton : Widget
	{
		public bool Primary;
		protected override void OnTextChanged(EventArgs e) { Invalidate(); base.OnTextChanged(e); }
		protected override void OnKeyDown(KeyEventArgs e)
		{
			if (e.KeyCode == Keys.Space || e.KeyCode == Keys.Enter) { e.Handled = true; OnClick(EventArgs.Empty); }
			base.OnKeyDown(e);
		}
		protected override bool IsInputKey(Keys k) { return (k & Keys.KeyCode) == Keys.Enter; }
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			Color fill = !Enabled ? Theme.Field : Primary ? (Down ? Theme.ActionDown : Hover ? Theme.ActionHover : Theme.Action) : Down ? Theme.Field : Hover ? Theme.FieldHover : BackColor;
			Theme.Fill(g, fill, ClientRectangle);
			if (!Primary) Theme.Frame(g, Enabled ? Theme.LineStrong : Theme.Line, ClientRectangle, Theme.Hair);
			Theme.Text(g, Text, Primary ? Theme.Launch : Theme.Body, !Enabled ? Theme.Muted : Primary ? Theme.OnAction : Theme.Ink, ClientRectangle, Theme.Center);
			if (Focused && ShowFocusCues) Theme.Frame(g, Primary ? Theme.OnAction : Theme.Ink, Rectangle.Inflate(ClientRectangle, -Theme.S(3), -Theme.S(3)), Theme.Hair);
		}
	}

	/// Minimize and close buttons of the window.
	class WindowButton : Widget
	{
		public bool IsClose;
		public WindowButton() { TabStop = false; }
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			Theme.Fill(g, Hover ? (IsClose ? Color.FromArgb(176, 62, 44) : Theme.FieldHover) : BackColor, ClientRectangle);
			int c = Theme.S(5), x = Width / 2, y = Height / 2;
			g.SmoothingMode = IsClose ? SmoothingMode.AntiAlias : SmoothingMode.None;
			using (Pen p = new Pen(Hover ? Theme.Ink : Theme.Muted, Theme.Hair))
				if (IsClose) { g.DrawLine(p, x - c, y - c, x + c, y + c); g.DrawLine(p, x + c, y - c, x - c, y + c); }
				else g.DrawLine(p, x - c, y, x + c, y);
		}
	}

	/// Categories on the left. The last one is set apart: it holds tools, not settings.
	class NavList : Widget
	{
		public string[] Items = new string[0];
		public event EventHandler Changed;
		int selected, hot = -1;
		int ItemH { get { return Theme.S(42); } }
		public NavList() { BackColor = Theme.Rail; }
		public int Selected
		{
			get { return selected; }
			set { if (value == selected || value < 0 || value >= Items.Length) return; selected = value; Invalidate(); if (Changed != null) Changed(this, EventArgs.Empty); }
		}
		Rectangle Item(int i) { return new Rectangle(0, i * ItemH + (i == Items.Length - 1 ? Theme.S(22) : 0), Width, ItemH); }
		int At(Point p) { for (int i = 0; i < Items.Length; ++i) if (Item(i).Contains(p)) return i; return -1; }
		protected override void OnMouseMove(MouseEventArgs e) { int h = At(e.Location); if (h != hot) { hot = h; Cursor = h >= 0 ? Cursors.Hand : Cursors.Default; Invalidate(); } base.OnMouseMove(e); }
		protected override void OnMouseLeave(EventArgs e) { hot = -1; base.OnMouseLeave(e); }
		protected override void OnMouseDown(MouseEventArgs e) { base.OnMouseDown(e); if (e.Button == MouseButtons.Left) Selected = At(e.Location); }
		protected override void OnKeyDown(KeyEventArgs e)
		{
			if (e.KeyCode == Keys.Up) Selected--; else if (e.KeyCode == Keys.Down) Selected++;
			base.OnKeyDown(e);
		}
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			Theme.Fill(g, BackColor, ClientRectangle);
			for (int i = 0; i < Items.Length; ++i)
			{
				Rectangle r = Item(i);
				if (i == Items.Length - 1) Theme.Fill(g, Theme.Line, Theme.S(24), r.Y - Theme.S(11), Width - Theme.S(48), Theme.Hair);
				if (i == selected) { Theme.Fill(g, Theme.Surface, r); Theme.Fill(g, Theme.Accent, r.X, r.Y, Theme.S(3), r.Height); }
				Theme.Text(g, Items[i], i == selected ? Theme.Strong : Theme.Body, i == selected || i == hot ? Theme.Ink : Theme.Muted, new Rectangle(Theme.S(24), r.Y, r.Width - Theme.S(28), r.Height), Theme.Left);
				if (i == selected) FocusRing(g, r);
			}
		}
	}

	/// One of 2-5 options; the segments share one field and fill the whole control column.
	class Segmented : Widget
	{
		public string[] Options = new string[0];
		public int Locked = -1;		// an option this computer cannot use: shown, not pickable
		public event EventHandler Changed;
		int selected = -1, hot = -1;
		public int Selected { get { return selected; } set { if (selected == value) return; selected = value; Invalidate(); } }
		Rectangle Seg(int i) { int a = Width * i / Options.Length, b = Width * (i + 1) / Options.Length; return new Rectangle(a, 0, b - a, Height); }
		int At(int x) { for (int i = 0; i < Options.Length; ++i) if (x >= Seg(i).Left && x < Seg(i).Right) return i; return -1; }
		void Pick(int i) { if (i < 0 || i >= Options.Length || i == selected || i == Locked) return; selected = i; Invalidate(); if (Changed != null) Changed(this, EventArgs.Empty); }
		protected override void OnMouseMove(MouseEventArgs e) { int h = At(e.X); if (h != hot) { hot = h; Invalidate(); } base.OnMouseMove(e); }
		protected override void OnMouseLeave(EventArgs e) { hot = -1; base.OnMouseLeave(e); }
		protected override void OnMouseDown(MouseEventArgs e) { base.OnMouseDown(e); if (e.Button == MouseButtons.Left) Pick(At(e.X)); }
		protected override void OnKeyDown(KeyEventArgs e)
		{
			if (e.KeyCode == Keys.Left) Pick(Math.Max(0, selected - 1)); else if (e.KeyCode == Keys.Right) Pick(selected + 1);
			base.OnKeyDown(e);
		}
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			Theme.Fill(g, Theme.Field, ClientRectangle);
			for (int i = 0; i < Options.Length; ++i)
			{
				Rectangle r = Seg(i);
				bool sel = i == selected, can = Enabled && i != Locked;
				if (sel) Theme.Fill(g, can ? Theme.Selected : Theme.FieldHover, r);
				else if (i == hot && can) Theme.Fill(g, Theme.FieldHover, r);
				if (i > 0) Theme.Fill(g, BackColor, r.X, 0, Theme.Hair, Height);
				Theme.Text(g, Options[i], Theme.Body, !can ? (sel ? Theme.Muted : Theme.Dim) : sel || i == hot ? Theme.Ink : Theme.Muted, r, Theme.Center);
			}
			FocusRing(g, ClientRectangle);
		}
	}

	/// On/off.
	class Toggle : Widget
	{
		public event EventHandler Changed;
		public bool ShowState;		// the word beside the switch
		bool on;
		public bool On { get { return on; } set { if (on == value) return; on = value; Invalidate(); } }
		public void Flip() { if (!Enabled) return; on = !on; Invalidate(); if (Changed != null) Changed(this, EventArgs.Empty); }
		protected override void OnMouseDown(MouseEventArgs e) { base.OnMouseDown(e); if (e.Button == MouseButtons.Left) Flip(); }
		protected override void OnKeyDown(KeyEventArgs e)
		{
			if (e.KeyCode == Keys.Space || (e.KeyCode == Keys.Left && on) || (e.KeyCode == Keys.Right && !on)) { e.Handled = true; Flip(); }
			base.OnKeyDown(e);
		}
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			int w = Theme.S(42), h = Theme.S(20), pad = Theme.S(3), knob = h - 2 * pad;
			Rectangle t = new Rectangle(0, (Height - h) / 2, w, h);
			Theme.Fill(g, BackColor, ClientRectangle);
			Theme.Fill(g, !Enabled ? Theme.Field : on ? Theme.Action : Theme.Field, t);
			if (!on || !Enabled) Theme.Frame(g, Enabled ? Theme.LineStrong : Theme.Line, t, Theme.Hair);
			Theme.Fill(g, !Enabled ? Theme.Dim : on ? Theme.Ink : Theme.Muted, on ? t.Right - pad - knob : t.X + pad, t.Y + pad, knob, knob);
			if (ShowState) Theme.Text(g, on ? "Увімкнено" : "Вимкнено", Theme.Body, !Enabled ? Theme.Dim : on ? Theme.Ink : Theme.Muted, new Rectangle(w + Theme.S(12), 0, Width - w - Theme.S(12), Height), Theme.Left);
			FocusRing(g, t);
		}
	}

	/// Number on a scale; the value stands at the right edge of the control column.
	class Slider : Widget
	{
		public int Min, Max = 100, Step = 1;
		public event EventHandler Changed;
		int val;
		bool drag;
		public int Value { get { return val; } set { if (val == value) return; val = value; Invalidate(); } }
		int TrackW { get { return Width - Theme.S(64); } }
		int Knob { get { return Theme.S(9); } }
		void Pick(int v)
		{
			v = Math.Max(Min, Math.Min(Max, Min + (int)Math.Round((v - Min) / (double)Step) * Step));
			if (v == val) return;
			val = v; Invalidate();
			if (Changed != null) Changed(this, EventArgs.Empty);
		}
		void FromMouse(int x) { Pick(Min + (int)Math.Round((x - Knob / 2.0) * (Max - Min) / (TrackW - Knob))); }
		protected override void OnMouseDown(MouseEventArgs e) { base.OnMouseDown(e); if (e.Button == MouseButtons.Left) { drag = true; FromMouse(e.X); } }
		protected override void OnMouseMove(MouseEventArgs e) { if (drag) FromMouse(e.X); base.OnMouseMove(e); }
		protected override void OnMouseUp(MouseEventArgs e) { drag = false; base.OnMouseUp(e); }
		protected override void OnKeyDown(KeyEventArgs e)
		{
			if (e.KeyCode == Keys.Left || e.KeyCode == Keys.Down) Pick(val - Step); else if (e.KeyCode == Keys.Right || e.KeyCode == Keys.Up) Pick(val + Step);
			base.OnKeyDown(e);
		}
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			int line = Theme.S(3), x = (int)((TrackW - Knob) * (Math.Max(Min, Math.Min(Max, val)) - Min) / (double)(Max - Min)), y = (Height - line) / 2, kh = Theme.S(20);
			Theme.Fill(g, BackColor, ClientRectangle);
			Theme.Fill(g, Enabled ? Theme.LineStrong : Theme.Line, 0, y, TrackW, line);
			if (Enabled) Theme.Fill(g, Theme.Accent, 0, y, x, line);
			Rectangle k = new Rectangle(x, (Height - kh) / 2, Knob, kh);
			Theme.Fill(g, !Enabled ? Theme.Dim : drag || Hover ? Color.White : Theme.Ink, k);
			Theme.Text(g, val.ToString(), Theme.Body, Enabled ? Theme.Ink : Theme.Dim, new Rectangle(TrackW, 0, Width - TrackW, Height), Theme.Right);
			FocusRing(g, Rectangle.Inflate(k, Theme.S(3), Theme.S(3)));
		}
	}

	/// One of many values: opens a list under the field.
	class DropList : Widget
	{
		public string[] Items = new string[0];
		public string Empty = "";
		public event EventHandler Changed;
		int selected = -1, closedAt;
		ToolStripDropDown pop;
		public int Selected { get { return selected; } set { if (selected == value) return; selected = value; Invalidate(); } }
		void Pick(int i) { if (i < 0 || i >= Items.Length || i == selected) return; selected = i; Invalidate(); if (Changed != null) Changed(this, EventArgs.Empty); }

		void Open()
		{
			if (Items.Length == 0 || pop != null || Environment.TickCount - closedAt < 200) return;
			ListPane list = new ListPane(Items, selected) { Size = new Size(Width, ListPane.HeightFor(Items.Length)) };
			ToolStripControlHost host = new ToolStripControlHost(list) { Margin = Padding.Empty, Padding = Padding.Empty, AutoSize = false, Size = list.Size };
			pop = new ToolStripDropDown { Padding = Padding.Empty, Margin = Padding.Empty, BackColor = Theme.Rail, Renderer = new PlainRenderer() };
			pop.Items.Add(host);
			list.Picked += delegate { int i = list.Hot; pop.Close(); Pick(i); };
			pop.Closed += delegate { ToolStripDropDown p = pop; pop = null; closedAt = Environment.TickCount; Invalidate(); if (IsHandleCreated) BeginInvoke((Action)p.Dispose); };
			pop.Show(this, new Point(0, Height));
			list.Focus();
			Invalidate();
		}
		class PlainRenderer : ToolStripRenderer { }

		protected override void OnMouseDown(MouseEventArgs e) { base.OnMouseDown(e); if (e.Button == MouseButtons.Left) Open(); }
		protected override bool IsInputKey(Keys k) { return (k & Keys.KeyCode) == Keys.Enter || base.IsInputKey(k); }
		protected override void OnKeyDown(KeyEventArgs e)
		{
			if (e.KeyCode == Keys.Enter || e.KeyCode == Keys.Space) Open();
			else if (e.KeyCode == Keys.Up) Pick(selected - 1); else if (e.KeyCode == Keys.Down) Pick(selected + 1);
			base.OnKeyDown(e);
		}
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			Theme.Fill(g, Enabled && (Hover || pop != null) ? Theme.FieldHover : Theme.Field, ClientRectangle);
			Theme.Text(g, selected >= 0 && selected < Items.Length ? Items[selected] : Empty, Theme.Body, Enabled ? Theme.Ink : Theme.Dim, new Rectangle(Theme.S(14), 0, Width - Theme.S(44), Height), Theme.Left);
			int x = Width - Theme.S(20), y = Height / 2, c = Theme.S(4);
			g.SmoothingMode = SmoothingMode.AntiAlias;
			using (Pen p = new Pen(Enabled ? Theme.Muted : Theme.Dim, 1.5f * Theme.Scale)) g.DrawLines(p, new[] { new PointF(x - c, y - c / 2f), new PointF(x, y + c / 2f), new PointF(x + c, y - c / 2f) });
			g.SmoothingMode = SmoothingMode.None;
			FocusRing(g, ClientRectangle);
		}
	}

	class ListPane : Widget
	{
		const int MaxRows = 9;
		static int RowH { get { return Theme.S(32); } }
		public static int HeightFor(int n) { return Math.Min(n, MaxRows) * RowH + 2 * Theme.Hair; }
		readonly string[] items;
		readonly int current;
		int top;
		bool bar;
		public int Hot;
		public event EventHandler Picked;
		public ListPane(string[] items, int sel) { this.items = items; current = sel; Hot = Math.Max(0, sel); BackColor = Theme.Rail; Reveal(true); }
		int MaxTop { get { return Math.Max(0, items.Length - MaxRows); } }
		void Reveal(bool centre) { if (centre) top = Hot - MaxRows / 2; else if (Hot < top) top = Hot; else if (Hot >= top + MaxRows) top = Hot - MaxRows + 1; top = Math.Max(0, Math.Min(MaxTop, top)); Invalidate(); }
		void Pick() { if (Picked != null && Hot >= 0 && Hot < items.Length) Picked(this, EventArgs.Empty); }
		void FromBar(int y) { top = Math.Max(0, Math.Min(MaxTop, (int)Math.Round((y / (double)Height) * items.Length - MaxRows / 2.0))); Invalidate(); }
		protected override void OnMouseMove(MouseEventArgs e) { if (bar) FromBar(e.Y); else { int h = Math.Min(items.Length - 1, top + e.Y / RowH); if (h != Hot) { Hot = h; Invalidate(); } } base.OnMouseMove(e); }
		protected override void OnMouseDown(MouseEventArgs e) { base.OnMouseDown(e); if (MaxTop > 0 && e.X > Width - Theme.S(14)) { bar = true; FromBar(e.Y); } }
		protected override void OnMouseUp(MouseEventArgs e) { base.OnMouseUp(e); if (bar) bar = false; else if (e.Button == MouseButtons.Left && ClientRectangle.Contains(e.Location)) Pick(); }
		protected override void OnMouseWheel(MouseEventArgs e) { top = Math.Max(0, Math.Min(MaxTop, top - Math.Sign(e.Delta) * 3)); Invalidate(); base.OnMouseWheel(e); }
		protected override bool IsInputKey(Keys k) { return (k & Keys.KeyCode) == Keys.Enter || base.IsInputKey(k); }
		protected override void OnKeyDown(KeyEventArgs e)
		{
			if (e.KeyCode == Keys.Up) { Hot = Math.Max(0, Hot - 1); Reveal(false); }
			else if (e.KeyCode == Keys.Down) { Hot = Math.Min(items.Length - 1, Hot + 1); Reveal(false); }
			else if (e.KeyCode == Keys.Enter || e.KeyCode == Keys.Space) Pick();
			base.OnKeyDown(e);
		}
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			Theme.Fill(g, BackColor, ClientRectangle);
			for (int i = top; i < items.Length && i < top + MaxRows; ++i)
			{
				Rectangle r = new Rectangle(Theme.Hair, Theme.Hair + (i - top) * RowH, Width - 2 * Theme.Hair, RowH);
				if (i == Hot) Theme.Fill(g, Theme.FieldHover, r);
				if (i == current) Theme.Fill(g, Theme.Accent, r.X, r.Y, Theme.S(3), r.Height);
				Theme.Text(g, items[i], i == current ? Theme.Strong : Theme.Body, i == current || i == Hot ? Theme.Ink : Theme.Muted, new Rectangle(Theme.S(14), r.Y, r.Width - Theme.S(28), r.Height), Theme.Left);
			}
			if (MaxTop > 0) Theme.Fill(g, Theme.LineStrong, Width - Theme.S(6), Height * top / items.Length, Theme.S(3), Height * MaxRows / items.Length);
			Theme.Frame(g, Theme.LineStrong, ClientRectangle, Theme.Hair);
		}
	}

	class ProgressLine : Widget
	{
		int percent;
		public int Percent { get { return percent; } set { percent = Math.Max(0, Math.Min(100, value)); Invalidate(); } }
		public ProgressLine() { TabStop = false; }
		protected override void OnPaint(PaintEventArgs e)
		{
			int h = Theme.S(4), y = (Height - h) / 2;
			Theme.Fill(e.Graphics, BackColor, ClientRectangle);
			Theme.Fill(e.Graphics, Theme.Field, 0, y, Width, h);
			Theme.Fill(e.Graphics, Theme.Accent, 0, y, Width * percent / 100, h);
		}
	}

	/// A setting: name and explanation on the left, its control in the shared control column, a hairline below.
	class Row : Widget
	{
		readonly string title;
		string hint;
		Color hintColor = Theme.Muted;
		readonly Widget control;
		public Row(string title, string hint, Widget control)
		{
			this.title = title; this.hint = hint; this.control = control;
			TabStop = false;
			SetStyle(ControlStyles.Selectable, false);
			if (control != null)
			{
				control.AccessibleName = title;
				Controls.Add(control);
				Toggle t = control as Toggle;
				if (t != null) Click += delegate { t.Flip(); };
			}
		}
		public void Explain(string text, Color c) { if (hint == text && hintColor == c) return; hint = text; hintColor = c; Invalidate(); }
		public void Allow(bool on) { control.Enabled = on; Invalidate(); }
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			Theme.Fill(g, BackColor, ClientRectangle);
			int w = (control != null ? control.Left : Width) - Theme.S(20), th = Theme.S(20), hh = Theme.S(18), y = (Height - th - (hint != null ? hh : 0)) / 2;
			Theme.Text(g, title, Theme.Body, control == null || control.Enabled ? Theme.Ink : Theme.Muted, new Rectangle(0, y, w, th), Theme.Left);
			Theme.Text(g, hint, Theme.Small, hintColor, new Rectangle(0, y + th, w, hh), Theme.Left);
			Theme.Fill(g, Theme.Line, 0, Height - Theme.Hair, Width, Theme.Hair);
		}
	}

	/// Camera height: units from the game at the size they have on the player's screen, and the height scale beside them.
	/// Game camera: pitch 37.5 degrees, 50 degrees across, so the screen shows 1.532 x height game units across the target.
	class CameraPane : Widget
	{
		public const double PixelsPerUnit = 5.0;	// of CameraPreview.jpg, see Tools\build_camera_preview.cs
		const double ScreenUnits = 1.532;
		public const int Min = 500, Max = 750, Step = 25, Standard = 650;	// the range and the standard of Generals SX (Contra's own is 403)
		public int ScreenPx = 1920;					// how wide the game is on the monitor
		public event EventHandler Changed;
		readonly Bitmap full, half;				// the picture and its half-size copy: drawing from the nearer one is quick enough to drag
		int val = Standard;
		bool drag, overScale;

		public CameraPane(Bitmap full, Bitmap half) { this.full = full; this.half = half; }
		public int Value { get { return val; } set { if (val == value) return; val = value; Invalidate(); } }
		Rectangle Pic { get { return new Rectangle(0, 0, Width - Theme.S(112), Height); } }
		int AxisX { get { return Pic.Right + Theme.S(28); } }
		int YOf(int v) { int pad = Theme.S(8); return pad + (int)((Height - 2 * pad) * (Max - v) / (double)(Max - Min)); }

		public static int Clamp(int v) { return Math.Max(Min, Math.Min(Max, v)); }
		static int Snap(double v) { return Clamp((int)Math.Round(v / Step) * Step); }
		public void Pick(int v) { if (v == val) return; val = v; Invalidate(); if (Changed != null) Changed(this, EventArgs.Empty); }
		void FromMouse(int y) { int pad = Theme.S(8); Pick(Snap(Max - (y - pad) * (Max - Min) / (double)(Height - 2 * pad))); }
		protected override void OnMouseDown(MouseEventArgs e) { base.OnMouseDown(e); if (e.Button == MouseButtons.Left && e.X > Pic.Right) { drag = true; FromMouse(e.Y); } }
		protected override void OnMouseMove(MouseEventArgs e)
		{
			if (drag) FromMouse(e.Y);
			if (overScale != e.X > Pic.Right) { overScale = !overScale; Cursor = overScale ? Cursors.SizeNS : Cursors.Default; Invalidate(); }
			base.OnMouseMove(e);
		}
		protected override void OnMouseLeave(EventArgs e) { overScale = false; base.OnMouseLeave(e); }
		protected override void OnMouseUp(MouseEventArgs e) { drag = false; base.OnMouseUp(e); }
		protected override void OnMouseWheel(MouseEventArgs e) { if (Enabled) Pick(Snap(val - Math.Sign(e.Delta) * Step)); base.OnMouseWheel(e); }	// like in the game: up = closer
		protected override void OnKeyDown(KeyEventArgs e)
		{
			if (e.KeyCode == Keys.Up) Pick(Snap(val + Step)); else if (e.KeyCode == Keys.Down) Pick(Snap(val - Step));
			base.OnKeyDown(e);
		}

		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			Rectangle pic = Pic;
			Theme.Fill(g, BackColor, ClientRectangle);
			Theme.Fill(g, Color.FromArgb(176, 157, 128), pic);		// the ground colour, for screens so small that the picture ends
			if (full != null)
			{
				double k = ScreenPx / (ScreenUnits * val) / PixelsPerUnit;		// screen pixels per pixel of the picture
				Bitmap scene = k <= 0.5 && half != null ? half : full;
				double z = k * full.Width / scene.Width, w = pic.Width / z, h = pic.Height / z;
				g.InterpolationMode = InterpolationMode.HighQualityBicubic;	// in GDI+ also several times faster than the plain Bilinear and Bicubic
				g.PixelOffsetMode = PixelOffsetMode.Half;
				g.SetClip(pic);
				if (w > scene.Width || h > scene.Height)
					g.DrawImage(scene, new RectangleF((float)(pic.X + (pic.Width - scene.Width * z) / 2), (float)(pic.Y + (pic.Height - scene.Height * z) / 2), (float)(scene.Width * z), (float)(scene.Height * z)));
				else
					g.DrawImage(scene, pic, (float)((scene.Width - w) / 2), (float)((scene.Height - h) / 2), (float)w, (float)h, GraphicsUnit.Pixel);
				g.ResetClip();
				g.PixelOffsetMode = PixelOffsetMode.Default;
			}
			if (val > Standard + 10)	// what the same piece of the screen holds at the standard height
			{
				double q = Standard / (double)val;
				Rectangle r = new Rectangle(pic.X + (int)(pic.Width * (1 - q) / 2), pic.Y + (int)(pic.Height * (1 - q) / 2), (int)(pic.Width * q), (int)(pic.Height * q));
				Theme.Frame(g, Theme.Ink, r, Theme.Hair);
				string s = "стандартна висота";
				Size sz = TextRenderer.MeasureText(g, s, Theme.Small, Size.Empty, TextFormatFlags.NoPadding);
				Rectangle plate = new Rectangle(r.X, r.Y, sz.Width + Theme.S(16), sz.Height + Theme.S(6));
				Theme.Fill(g, Theme.Rail, plate);
				Theme.Text(g, s, Theme.Small, Theme.Ink, plate, Theme.Center);
			}
			if (!Enabled) using (SolidBrush b = new SolidBrush(Color.FromArgb(150, Theme.Surface))) g.FillRectangle(b, pic);

			int ax = AxisX, line = Theme.Hair;
			Theme.Fill(g, Theme.LineStrong, ax, YOf(Max), line, YOf(Min) - YOf(Max) + line);
			for (int v = Min; v <= Max; v += Step)
			{
				if (v == Standard) continue;
				bool major = v % 50 == 0;
				Theme.Fill(g, Theme.LineStrong, ax, YOf(v), Theme.S(major ? 12 : 6), line);
				if (major) Theme.Text(g, v.ToString(), Theme.Small, Math.Abs(v - val) < 13 && Enabled ? Theme.Ink : Theme.Muted, new Rectangle(ax + Theme.S(20), YOf(v) - Theme.S(10), Theme.S(60), Theme.S(20)), Theme.Left);
			}
			int sy = YOf(Standard);
			Theme.Fill(g, Enabled ? Theme.Accent : Theme.Dim, ax, sy - line / 2, Theme.S(16), line * 2);
			Theme.Text(g, Standard.ToString(), Theme.Small, Enabled ? Theme.Accent : Theme.Dim, new Rectangle(ax + Theme.S(20), sy - Theme.S(10), Theme.S(64), Theme.S(20)), Theme.Left);
			Theme.Text(g, "стандарт", Theme.Small, Enabled ? Theme.Accent : Theme.Dim, new Rectangle(ax + Theme.S(20), sy + Theme.S(6), Theme.S(64), Theme.S(18)), Theme.Left);

			int y = YOf(Clamp(val));
			Rectangle knob = new Rectangle(ax - Theme.S(10), y - Theme.S(4), Theme.S(21), Theme.S(9));
			Theme.Fill(g, !Enabled ? Theme.Dim : drag || overScale ? Color.White : Theme.Ink, knob);
			FocusRing(g, Rectangle.Inflate(knob, Theme.S(3), Theme.S(3)));
		}
	}

	// ------------------------------------------------------------------------------------------------
	// Settings: own ini next to the exe; the first run takes the values the old Contra launcher saved.
	// ------------------------------------------------------------------------------------------------
	class Settings
	{
		readonly string path;
		readonly SortedDictionary<string, string> values = new SortedDictionary<string, string>(StringComparer.OrdinalIgnoreCase);
		static readonly string[,] Defaults = {
			{ "LangRU", "True" }, { "LangEN", "False" }, { "LeikezeHotkeys", "True" }, { "LegacyHotkeys", "False" },
			{ "VoNew", "False" }, { "VoStandard", "True" },
			{ "MusicStandard", "False" }, { "MusicNew", "False" }, { "MusicTheScore", "True" },
			{ "GenPicGoo", "False" }, { "GenPicDef", "True" }, { "LangF", "True" }, { "Fog", "False" }, { "WaterEffects", "True" },
			{ "ExtraBuildingProps", "True" }, { "ControlBarPro", "True" }, { "ControlBarContra", "False" },
			{ "ControlBarStandard", "False" }, { "CameosDouble", "True" }, { "CameosStandard", "False" },
			{ "Quickstart", "True" }, { "Windowed", "False" }, { "Borderless", "False" } };

		public Settings(string path)
		{
			this.path = path;
			for (int i = 0; i < Defaults.GetLength(0); ++i) values[Defaults[i, 0]] = Defaults[i, 1];
			if (File.Exists(path))
			{
				foreach (string line in File.ReadAllLines(path, Encoding.UTF8))
				{
					int eq = line.IndexOf('=');
					if (eq > 0 && !line.StartsWith(";")) values[line.Substring(0, eq).Trim()] = line.Substring(eq + 1).Trim();
				}
			}
			else
			{
				ImportOldLauncher();
				Save();
			}
		}

		void ImportOldLauncher()
		{
			try
			{
				string root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Contra");
				if (!Directory.Exists(root)) return;
				FileInfo newest = null;
				foreach (string dir in Directory.GetDirectories(root, "Contra_Launcher.exe_Url_*"))
					foreach (string f in Directory.GetFiles(dir, "user.config", SearchOption.AllDirectories))
					{
						FileInfo fi = new FileInfo(f);
						if (newest == null || fi.LastWriteTime > newest.LastWriteTime) newest = fi;
					}
				if (newest == null) return;
				string xml = File.ReadAllText(newest.FullName);
				foreach (Match m in Regex.Matches(xml, "<setting name=\"([A-Za-z0-9_]+)\"[^>]*>\\s*<value>([^<]*)</value>"))
					if (values.ContainsKey(m.Groups[1].Value)) values[m.Groups[1].Value] = m.Groups[2].Value;
			}
			catch (Exception) { }
		}

		public bool Get(string key) { string v; return values.TryGetValue(key, out v) && v.Equals("True", StringComparison.OrdinalIgnoreCase); }
		public void Set(string key, bool v) { values[key] = v ? "True" : "False"; }

		public void Save()
		{
			try
			{
				StringBuilder sb = new StringBuilder("; Generals SX - налаштування лаунчера\r\n");
				foreach (KeyValuePair<string, string> kv in values) sb.Append(kv.Key).Append(" = ").Append(kv.Value).Append("\r\n");
				File.WriteAllText(path, sb.ToString(), new UTF8Encoding(false));
			}
			catch (Exception) { }
		}
	}

	// ------------------------------------------------------------------------------------------------
	// Options.ini in Documents: plain "Key = value" lines.
	// ------------------------------------------------------------------------------------------------
	class OptionsIni
	{
		public readonly string Path;
		public OptionsIni(string path) { Path = path; }
		public bool Exists { get { return File.Exists(Path); } }

		public string Get(string key)
		{
			if (!Exists) return null;
			Match m = Regex.Match(File.ReadAllText(Path), "^" + Regex.Escape(key) + "[ \\t]*=[ \\t]*([^\\r\\n]*?)[ \\t]*\\r?$", RegexOptions.Multiline | RegexOptions.IgnoreCase);
			return m.Success ? m.Groups[1].Value : null;
		}

		public bool GetBool(string key, bool fallback)
		{
			string v = Get(key);
			if (string.IsNullOrEmpty(v)) return fallback;
			return v.Equals("yes", StringComparison.OrdinalIgnoreCase) || v.Equals("true", StringComparison.OrdinalIgnoreCase) || v == "1";
		}

		public void Set(string key, string value)
		{
			if (!Exists) return;
			File.SetAttributes(Path, FileAttributes.Normal);
			string text = File.ReadAllText(Path);
			string nl = text.Contains("\r\n") ? "\r\n" : "\n";
			Regex re = new Regex("^" + Regex.Escape(key) + "[ \\t]*=[^\\r\\n]*", RegexOptions.Multiline | RegexOptions.IgnoreCase);
			if (re.IsMatch(text)) text = re.Replace(text, key + " = " + value, 1);
			else text = text.TrimEnd('\r', '\n') + nl + key + " = " + value + nl;
			File.WriteAllText(Path, text, Encoding.ASCII);
		}

		public void SetCustomGraphics(string key, string value)
		{
			Set(key, value);
			Set("StaticGameLOD", "Custom");
		}
	}

	// ------------------------------------------------------------------------------------------------
	// Game folder operations (renaming Contra .ctr <-> .big, generals.ctr -> generals.exe, flags).
	// ------------------------------------------------------------------------------------------------
	class Game
	{
		public readonly string Dir;
		public readonly string DataDir;
		const string P = "ContraXBeta2";

		static readonly string[] AllParts = {
			"!!" + P + "_DisableExtraBuildingProps", "!!" + P + "_CameosHD", "!!" + P + "_ControlBarPro", "!!" + P + "_ControlBarStandard",
			"!" + P + "_GameData", "!!" + P + "_DisableFogEffects", "!!" + P + "_DisableWaterEffects", "!!" + P + "_FunnyGeneralPortraits",
			"!!" + P + "_Patch1", "!" + P + "_INI", "!" + P + "_Maps", "!" + P + "_AI", "!" + P + "_Terrain", "!" + P + "_Textures",
			"!" + P + "_W3D", "!" + P + "_Window", "!" + P + "_Audio", "!" + P + "_UnitVoicesNative", "!" + P + "_UnitVoicesEnglish",
			"!" + P + "_NewMusic", "!!" + P + "_MusicEnhanced", "!!" + P + "_MusicTheScore",
			"!" + P + "_HotkeysLeikeze_English", "!" + P + "_HotkeysLeikeze_Russian", "!" + P + "_HotkeysOriginal_English", "!" + P + "_HotkeysOriginal_Russian" };

		static readonly string[] AlwaysOn = {
			"!" + P + "_INI", "!" + P + "_Maps", "!" + P + "_AI", "!" + P + "_Terrain", "!" + P + "_Textures", "!" + P + "_W3D",
			"!" + P + "_Window", "!" + P + "_Audio", "!" + P + "_GameData", "!!" + P + "_Patch1" };

		public Game(string dir, string dataDir = null)
		{
			Dir = dir;
			DataDir = dataDir ?? System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "Command and Conquer Generals Zero Hour Data");
		}

		public string F(string name) { return System.IO.Path.Combine(Dir, name); }
		public string D(string name) { return System.IO.Path.Combine(DataDir, name); }
		string SwapFlag { get { return F("Contra_S\\Launcher\\options_swapped.flag"); } }

		static void Normal(string path) { if (File.Exists(path)) File.SetAttributes(path, FileAttributes.Normal); }

		void Enable(string part)
		{
			try { if (File.Exists(F(part + ".ctr")) && !File.Exists(F(part + ".big"))) File.Move(F(part + ".ctr"), F(part + ".big")); }
			catch (Exception) { }
		}

		public void ResetAll()
		{
			foreach (string part in AllParts)
			{
				try
				{
					if (File.Exists(F(part + ".big")) && File.Exists(F(part + ".ctr"))) File.Delete(F(part + ".big"));
					else if (File.Exists(F(part + ".big"))) File.Move(F(part + ".big"), F(part + ".ctr"));
				}
				catch (Exception) { }
			}
			try { if (File.Exists(F("langdata1.dat")) && !File.Exists(F("langdata.dat"))) File.Move(F("langdata1.dat"), F("langdata.dat")); } catch (Exception) { }
			try
			{
				if (Directory.Exists(F("Data\\Scripts")))
					foreach (string f in Directory.GetFiles(F("Data\\Scripts"), "*.backup"))
					{
						string orig = f.Substring(0, f.Length - ".backup".Length);
						File.Copy(f, orig, true);
						File.Delete(f);
					}
			}
			catch (Exception) { }
			try
			{
				if (File.Exists(F("generals_zh.exe")))
				{
					Normal(F("generals.exe")); Normal(F("generals_zh.exe"));
					File.Copy(F("generals_zh.exe"), F("generals.exe"), true);
				}
			}
			catch (Exception) { }
		}

		public void ParkVanillaOptions()
		{
			try
			{
				if (File.Exists(SwapFlag) || !File.Exists(D("Options.ini")) || !File.Exists(D("Options_CTR.ini"))) return;
				Normal(D("Options.ini")); Normal(D("Options_ZH.ini")); Normal(D("Options_CTR.ini"));
				File.Copy(D("Options.ini"), D("Options_ZH.ini"), true);
				File.Copy(D("Options_CTR.ini"), D("Options.ini"), true);
				File.WriteAllText(SwapFlag, "Options.ini = Contra, Options_ZH.ini = vanilla");
			}
			catch (Exception) { }
		}

		public void RestoreVanillaOptions()
		{
			try
			{
				if (!File.Exists(SwapFlag)) return;
				if (File.Exists(D("Options_ZH.ini")) && File.Exists(D("Options.ini")))
				{
					Normal(D("Options.ini")); Normal(D("Options_ZH.ini")); Normal(D("Options_CTR.ini"));
					File.Copy(D("Options.ini"), D("Options_CTR.ini"), true);
					File.Copy(D("Options_ZH.ini"), D("Options.ini"), true);
				}
				File.Delete(SwapFlag);
			}
			catch (Exception) { }
		}

		public void EnableParts(Settings s)
		{
			ResetAll();
			foreach (string part in AlwaysOn) Enable(part);
			Enable("!" + P + (s.Get("VoNew") ? "_UnitVoicesNative" : "_UnitVoicesEnglish"));
			string lang = s.Get("LangRU") ? "_Russian" : "_English";
			Enable("!" + P + (s.Get("LeikezeHotkeys") ? "_HotkeysLeikeze" : "_HotkeysOriginal") + lang);
			if (s.Get("MusicNew")) Enable("!!" + P + "_MusicEnhanced");
			else if (s.Get("MusicTheScore")) Enable("!!" + P + "_MusicTheScore");
			if (!s.Get("Fog")) Enable("!!" + P + "_DisableFogEffects");
			if (!s.Get("WaterEffects")) Enable("!!" + P + "_DisableWaterEffects");
			if (s.Get("GenPicGoo")) Enable("!!" + P + "_FunnyGeneralPortraits");
			if (s.Get("ControlBarPro")) Enable("!!" + P + "_ControlBarPro");
			else if (s.Get("ControlBarStandard")) Enable("!!" + P + "_ControlBarStandard");
			if (s.Get("CameosDouble")) Enable("!!" + P + "_CameosHD");
			if (!s.Get("ExtraBuildingProps")) Enable("!!" + P + "_DisableExtraBuildingProps");
			try { if (!s.Get("LangF") && File.Exists(F("langdata.dat"))) File.Move(F("langdata.dat"), F("langdata1.dat")); } catch (Exception) { }
			try
			{
				if (Directory.Exists(F("Data\\Scripts")))
					foreach (string f in Directory.GetFiles(F("Data\\Scripts")))
						if (!f.EndsWith(".backup", StringComparison.OrdinalIgnoreCase)) { File.Copy(f, f + ".backup", true); File.Delete(f); }
			}
			catch (Exception) { }
		}

		static bool SameFile(string a, string b)
		{
			FileInfo fa = new FileInfo(a), fb = new FileInfo(b);
			if (!fa.Exists || !fb.Exists || fa.Length != fb.Length) return false;
			return File.ReadAllBytes(a).SequenceEqual(File.ReadAllBytes(b));
		}

		public void InstallExe()
		{
			if (!File.Exists(F("generals.ctr"))) throw new IOException("Немає generals.ctr у папці гри.");
			Normal(F("generals.exe")); Normal(F("generals_zh.exe")); Normal(F("generals.ctr"));
			if (File.Exists(F("generals.exe")) && !File.Exists(F("generals_zh.exe")) && !SameFile(F("generals.exe"), F("generals.ctr")))
				File.Copy(F("generals.exe"), F("generals_zh.exe"), false);
			File.Copy(F("generals.ctr"), F("generals.exe"), true);
		}

		public static bool Running(string name) { return Process.GetProcessesByName(name).Length > 0; }

		[DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr OpenProcess(int access, bool inherit, int pid);
		[DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool QueryFullProcessImageName(IntPtr h, int flags, StringBuilder name, ref int size);
		[DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
		[DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern int GetFinalPathNameByHandle(Microsoft.Win32.SafeHandles.SafeFileHandle h, StringBuilder name, int size, int flags);

		/// Is the game of this folder running? A generals.exe from elsewhere (a test match, another install) does not count:
		/// it blocked the launch button, and closing the launcher left the game's files in place.
		public bool Running()
		{
			string mine = null;
			foreach (Process p in Process.GetProcessesByName("generals"))
				using (p)
				{
					IntPtr h = OpenProcess(0x1000, false, p.Id);	// PROCESS_QUERY_LIMITED_INFORMATION: works for a game run as administrator too
					if (h == IntPtr.Zero)
					{
						if (Marshal.GetLastWin32Error() == 87) continue;	// it has just ended
						return true;	// cannot tell: better not touch the files
					}
					StringBuilder name = new StringBuilder(1024);
					int size = name.Capacity;
					bool known = QueryFullProcessImageName(h, 0, name, ref size);
					CloseHandle(h);
					if (!known) return true;
					if (mine == null) mine = RealPath(F("generals.exe"));
					if (string.Equals(name.ToString(), mine, StringComparison.OrdinalIgnoreCase)) return true;
				}
			return false;
		}

		/// The path without links and short names, as Windows gives it for a process.
		static string RealPath(string path)
		{
			try
			{
				using (FileStream f = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
				{
					StringBuilder name = new StringBuilder(1024);
					int n = GetFinalPathNameByHandle(f.SafeFileHandle, name, name.Capacity, 0);
					if (n > 0 && n < name.Capacity)
					{
						string s = name.ToString();
						return s.StartsWith(@"\\?\UNC\") ? @"\\" + s.Substring(8) : s.StartsWith(@"\\?\") ? s.Substring(4) : s;
					}
				}
			}
			catch (Exception) { }
			return System.IO.Path.GetFullPath(path);
		}

		public string ModVersion()
		{
			try
			{
				string vf = F("Contra_S\\version.txt");
				if (File.Exists(vf))
				{
					string v = File.ReadAllText(vf, Encoding.UTF8).Trim().TrimStart('v', 'V');
					if (v.Length > 0) return v;
				}
			}
			catch (Exception) { }
			return "1.0";
		}

		/// MaxCameraHeight of the installed Contra, read from its GameData archive.
		public int StandardCameraHeight(int fallback)
		{
			foreach (string ext in new[] { ".big", ".ctr" })
			{
				try
				{
					string path = F("!" + P + "_GameData" + ext);
					if (!File.Exists(path)) continue;
					using (FileStream fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
					{
						byte[] head = Read(fs, 0, 16);
						byte[] dir = Read(fs, 16, BigEndian(head, 12));
						for (int o = 0, n = BigEndian(head, 8); n > 0 && o + 9 < dir.Length; --n)
						{
							int end = Array.IndexOf(dir, (byte)0, o + 8);
							if (Encoding.ASCII.GetString(dir, o + 8, end - o - 8).Equals("Data\\INI\\GameData.ini", StringComparison.OrdinalIgnoreCase))
							{
								Match m = Regex.Match(Encoding.ASCII.GetString(Read(fs, BigEndian(dir, o), BigEndian(dir, o + 4))), @"^\s*MaxCameraHeight\s*=\s*(\d+)", RegexOptions.Multiline);
								if (m.Success) return int.Parse(m.Groups[1].Value);
							}
							o = end + 1;
						}
					}
				}
				catch (Exception) { }
			}
			return fallback;
		}
		static int BigEndian(byte[] d, int o) { return d[o] << 24 | d[o + 1] << 16 | d[o + 2] << 8 | d[o + 3]; }
		static byte[] Read(Stream s, long at, int size)
		{
			byte[] d = new byte[size];
			s.Position = at;
			for (int got = 0, n; got < size; got += n) if ((n = s.Read(d, got, size - got)) <= 0) break;
			return d;
		}

		public bool Flag(string name) { return File.Exists(F("Contra_S\\" + name + ".on")); }
		public void SetFlag(string name, bool on)
		{
			string onPath = F("Contra_S\\" + name + ".on"), offPath = F("Contra_S\\" + name + ".off");
			if (on && !File.Exists(onPath)) { if (File.Exists(offPath)) File.Move(offPath, onPath); else File.WriteAllText(onPath, ""); }
			if (!on && File.Exists(onPath)) { if (File.Exists(offPath)) File.Delete(offPath); File.Move(onPath, offPath); }
		}

		[DllImport("d3d11.dll")] static extern int D3D11CreateDevice(IntPtr adapter, int driver, IntPtr software, uint flags, int[] levels, uint count, uint sdk, IntPtr device, IntPtr level, IntPtr context);
		[DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern IntPtr LoadLibrary(string name);
		static bool? dx11;

		/// What the game needs for DirectX 11: a graphics card of feature level 11_0 and the shader compiler of Windows.
		/// The game asks the same before it starts (ContraSX_DX11_Hardware).
		public static bool DX11Supported()
		{
			if (dx11 == null)
				try { dx11 = LoadLibrary("d3dcompiler_47.dll") != IntPtr.Zero && D3D11CreateDevice(IntPtr.Zero, 1, IntPtr.Zero, 0, new[] { 0xb000 }, 1, 7, IntPtr.Zero, IntPtr.Zero, IntPtr.Zero) >= 0; }
				catch (Exception) { dx11 = false; }
			return dx11.Value;
		}

		/// What to tell when DirectX 11 was on but did not start last time, else null.
		public string DX11Failed()
		{
			try
			{
				string path = F("Contra_S\\status.txt");
				if (File.Exists(path) && File.ReadAllLines(path).Any(l => l.StartsWith("DX11:") && l.Contains("D3D8 is used")))
					return "Минулого разу не запустився, гра працювала на DirectX 8";
			}
			catch (Exception) { }
			return null;
		}
	}

	// ------------------------------------------------------------------------------------------------
	// GitHub Releases updater (Validolio11/Generals-SX). Uses .NET 4 built-in HTTP + JSON + ZipArchive.
	// ------------------------------------------------------------------------------------------------
	class ReleaseInfo
	{
		public string Tag;
		public string VersionText;
		public Version Version;
		public string HtmlUrl;
		public string AssetName;
		public string DownloadUrl;
		public long AssetSize;
		public bool IsZip;
	}

	static class GitHubUpdater
	{
		public const string Repo = "Validolio11/Generals-SX";
		public const string RepoUrl = "https://github.com/" + Repo;
		const string ApiLatest = "https://api.github.com/repos/" + Repo + "/releases/latest";

		static void EnsureTls()
		{
			try { ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072 | SecurityProtocolType.Tls12; }
			catch (Exception) { }
		}

		public static Version ParseVersion(string s)
		{
			if (string.IsNullOrEmpty(s)) return new Version(1, 0);
			Match m = Regex.Match(s.Trim(), @"(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:\.(\d+))?");
			if (!m.Success) return new Version(1, 0);
			int major = int.Parse(m.Groups[1].Value);
			int minor = m.Groups[2].Success ? int.Parse(m.Groups[2].Value) : 0;
			int build = m.Groups[3].Success ? int.Parse(m.Groups[3].Value) : 0;
			int rev = m.Groups[4].Success ? int.Parse(m.Groups[4].Value) : 0;
			return m.Groups[4].Success ? new Version(major, minor, build, rev)
				: m.Groups[3].Success ? new Version(major, minor, build)
				: new Version(major, minor);
		}

		public static ReleaseInfo CheckLatest()
		{
			EnsureTls();
			HttpWebRequest req = (HttpWebRequest)WebRequest.Create(ApiLatest);
			req.UserAgent = "Generals-SX-Launcher/1.0";
			req.Accept = "application/vnd.github+json";
			req.Timeout = 10000;
			req.ReadWriteTimeout = 10000;
			string json;
			using (HttpWebResponse resp = (HttpWebResponse)req.GetResponse())
			using (Stream s = resp.GetResponseStream())
			using (StreamReader sr = new StreamReader(s, Encoding.UTF8))
				json = sr.ReadToEnd();

			JavaScriptSerializer ser = new JavaScriptSerializer();
			Dictionary<string, object> obj = ser.DeserializeObject(json) as Dictionary<string, object>;
			if (obj == null) throw new InvalidOperationException("Некоректна відповідь GitHub.");

			ReleaseInfo info = new ReleaseInfo();
			info.Tag = obj.ContainsKey("tag_name") ? Convert.ToString(obj["tag_name"]) : "";
			info.VersionText = info.Tag.TrimStart('v', 'V');
			if (string.IsNullOrEmpty(info.VersionText)) info.VersionText = "1.0";
			info.Version = ParseVersion(info.VersionText);
			info.HtmlUrl = obj.ContainsKey("html_url") ? Convert.ToString(obj["html_url"]) : RepoUrl + "/releases";

			object[] assets = obj.ContainsKey("assets") ? obj["assets"] as object[] : null;
			if (assets != null)
			{
				Dictionary<string, object> zipAsset = null;
				Dictionary<string, object> exeAsset = null;
				foreach (object a in assets)
				{
					Dictionary<string, object> d = a as Dictionary<string, object>;
					if (d == null || !d.ContainsKey("name") || !d.ContainsKey("browser_download_url")) continue;
					string name = Convert.ToString(d["name"]);
					if (name.EndsWith(".zip", StringComparison.OrdinalIgnoreCase) && zipAsset == null) zipAsset = d;
					else if (name.EndsWith(".exe", StringComparison.OrdinalIgnoreCase) && exeAsset == null) exeAsset = d;
				}
				Dictionary<string, object> chosen = zipAsset ?? exeAsset;
				if (chosen != null)
				{
					info.AssetName = Convert.ToString(chosen["name"]);
					info.DownloadUrl = Convert.ToString(chosen["browser_download_url"]);
					info.AssetSize = chosen.ContainsKey("size") ? Convert.ToInt64(chosen["size"]) : 0;
					info.IsZip = chosen == zipAsset;
				}
			}
			return info;
		}

		public static bool DownloadAndApply(Game game, ReleaseInfo rel, Action<int, string> onProgress, out string message, out bool needRestart)
		{
			needRestart = false;
			message = "";
			EnsureTls();
			if (string.IsNullOrEmpty(rel.DownloadUrl))
			{
				Process.Start(rel.HtmlUrl ?? RepoUrl + "/releases");
				message = "Відкрито сторінку релізу на GitHub.";
				return true;
			}

			string tempRoot = Path.Combine(Path.GetTempPath(), "GeneralsSX_Update");
			try { if (Directory.Exists(tempRoot)) Directory.Delete(tempRoot, true); } catch (Exception) { }
			Directory.CreateDirectory(tempRoot);
			string filePath = Path.Combine(tempRoot, rel.AssetName);

			onProgress(0, "Підключення до GitHub...");
			HttpWebRequest req = (HttpWebRequest)WebRequest.Create(rel.DownloadUrl);
			req.UserAgent = "Generals-SX-Launcher/1.0";
			req.Timeout = 20000;
			req.ReadWriteTimeout = 30000;
			using (HttpWebResponse resp = (HttpWebResponse)req.GetResponse())
			using (Stream src = resp.GetResponseStream())
			using (FileStream dst = File.Create(filePath))
			{
				long total = resp.ContentLength > 0 ? resp.ContentLength : rel.AssetSize;
				byte[] buf = new byte[65536];
				long got = 0;
				int n;
				DateTime lastUi = DateTime.MinValue;
				while ((n = src.Read(buf, 0, buf.Length)) > 0)
				{
					dst.Write(buf, 0, n);
					got += n;
					if ((DateTime.Now - lastUi).TotalMilliseconds >= 80)
					{
						lastUi = DateTime.Now;
						int pct = total > 0 ? (int)Math.Min(95, got * 95 / total) : 50;
						string mb = total > 0
							? string.Format("Завантаження {0:0.0} / {1:0.0} МБ...", got / 1048576.0, total / 1048576.0)
							: string.Format("Завантаження {0:0.0} МБ...", got / 1048576.0);
						onProgress(pct, mb);
					}
				}
			}

			if (!rel.IsZip)
			{
				onProgress(100, "Запуск інсталятора...");
				ProcessStartInfo psi = new ProcessStartInfo(filePath, "/dir \"" + game.Dir + "\"");
				psi.UseShellExecute = true;
				Process.Start(psi);
				needRestart = true;
				message = "Запущено інсталятор оновлення.";
				return true;
			}

			onProgress(96, "Розпакування оновлення...");
			game.ResetAll();
			string launcherRel = "Contra_S\\Launcher\\Generals SX.exe";
			string stagedLauncher = null;
			using (ZipArchive zip = ZipFile.OpenRead(filePath))
			{
				foreach (ZipArchiveEntry entry in zip.Entries)
				{
					if (string.IsNullOrEmpty(entry.Name) || entry.FullName.EndsWith("/")) continue;
					string relPath = entry.FullName.Replace('/', '\\');
					// Keep user's local launcher settings
					if (relPath.Equals("Contra_S\\Launcher\\launcher.ini", StringComparison.OrdinalIgnoreCase) ||
						relPath.Equals("Contra_S\\Launcher\\options_swapped.flag", StringComparison.OrdinalIgnoreCase))
						continue;
					// Stage running launcher exe for self-replace on exit
					if (relPath.Equals(launcherRel, StringComparison.OrdinalIgnoreCase))
					{
						stagedLauncher = Path.Combine(tempRoot, "Generals SX.new.exe");
						entry.ExtractToFile(stagedLauncher, true);
						continue;
					}
					// Keep friend's .big / .ctr extension for hotkey language archives
					if (relPath.IndexOf('\\') < 0 && relPath.StartsWith("!ContraXBeta2_Hotkeys", StringComparison.OrdinalIgnoreCase))
					{
						string baseName = Path.GetFileNameWithoutExtension(relPath);
						if (File.Exists(game.F(baseName + ".big"))) relPath = baseName + ".big";
						else if (File.Exists(game.F(baseName + ".ctr"))) relPath = baseName + ".ctr";
					}
					string target = game.F(relPath);
					string targetDir = Path.GetDirectoryName(target);
					if (!string.IsNullOrEmpty(targetDir)) Directory.CreateDirectory(targetDir);
					if (File.Exists(target)) File.SetAttributes(target, FileAttributes.Normal);
					entry.ExtractToFile(target, true);
				}
			}

			try { File.WriteAllText(game.F("Contra_S\\version.txt"), rel.VersionText + "\r\n", new UTF8Encoding(false)); }
			catch (Exception) { }

			if (stagedLauncher != null && File.Exists(stagedLauncher))
			{
				onProgress(100, "Перезапуск лаунчера...");
				string dstExe = game.F(launcherRel);
				string cmdPath = Path.Combine(tempRoot, "apply_launcher.cmd");
				string script = "@echo off\r\n" +
					"ping 127.0.0.1 -n 2 >nul\r\n" +
					"copy /Y \"" + stagedLauncher + "\" \"" + dstExe + "\" >nul\r\n" +
					"start \"\" \"" + dstExe + "\"\r\n" +
					"rmdir /S /Q \"" + tempRoot + "\" >nul 2>&1\r\n";
				File.WriteAllText(cmdPath, script, Encoding.Default);
				ProcessStartInfo psi = new ProcessStartInfo("cmd.exe", "/c \"" + cmdPath + "\"");
				psi.WindowStyle = ProcessWindowStyle.Hidden;
				psi.CreateNoWindow = true;
				Process.Start(psi);
				needRestart = true;
				message = "Оновлено до v" + rel.VersionText + ". Перезапуск...";
				return true;
			}

			try { Directory.Delete(tempRoot, true); } catch (Exception) { }
			onProgress(100, "Оновлено до v" + rel.VersionText);
			message = "Оновлено до версії v" + rel.VersionText + ".";
			return true;
		}
	}

	// ------------------------------------------------------------------------------------------------
	// Main window: categories on the left, one page of settings, the launch bar at the bottom.
	// ------------------------------------------------------------------------------------------------
	class MainForm : Form
	{
		// The grid, in 96 dpi pixels.
		const int BaseW = 1080, BaseH = 720, RailW = 216, TopH = 36, BarH = 80;
		const int PageW = BaseW - RailW, Margin0 = 40, ContentW = PageW - 2 * Margin0, CtrlW = 360, CtrlX = ContentW - CtrlW;
		const int HeadH = 64;	// page title above the first row

		const int PScreen = 0, PQuality = 1, PCamera = 2, PInterface = 3, PSound = 4, PTools = 5;
		static readonly string[] PageNames = { "Екран", "Якість", "Камера", "Інтерфейс", "Мова і звук", "Інструменти" };

		readonly Game game;
		readonly Settings settings;
		readonly OptionsIni options;
		readonly Bitmap emblem, scene, sceneHalf;
		readonly NavList nav = new NavList();
		readonly Panel[] pages = new Panel[PageNames.Length];
		readonly PushButton launch = new PushButton { Primary = true };
		readonly PushButton updateOffer = new PushButton { Text = "Оновити" };
		readonly TextLine status = new TextLine(Theme.Body, Theme.Muted);
		readonly System.Windows.Forms.Timer watch = new System.Windows.Forms.Timer { Interval = 1500 };
		readonly System.Windows.Forms.Timer saver = new System.Windows.Forms.Timer { Interval = 350 };
		readonly Dictionary<string, Action> unsaved = new Dictionary<string, Action>();
		bool gameStarted, shotOnly;
		readonly bool live;		// a real launch, not a picture for a test

		[DllImport("user32.dll")] static extern bool ReleaseCapture();
		[DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h, int msg, IntPtr w, IntPtr l);
		[DllImport("user32.dll")] static extern uint GetDpiForSystem();

		internal static float DetectScale(float? overrideScale)
		{
			float s = 1.0f;
			if (overrideScale.HasValue) return overrideScale.Value;
			try
			{
				uint dpi = GetDpiForSystem();
				if (dpi >= 72 && dpi <= 384) s = dpi / 96f;
			}
			catch (Exception)
			{
				using (Graphics g = Graphics.FromHwnd(IntPtr.Zero)) s = g.DpiX / 96f;
			}
			Rectangle wa = Screen.PrimaryScreen.WorkingArea;
			return Math.Max(0.75f, Math.Min(s, Math.Min(wa.Width * 0.96f / BaseW, wa.Height * 0.96f / BaseH)));
		}

		protected override CreateParams CreateParams
		{
			get
			{
				CreateParams p = base.CreateParams;
				p.ClassStyle |= 0x20000;	// CS_DROPSHADOW: the window has no system frame
				p.Style |= 0x20000;			// WS_MINIMIZEBOX: minimize from the taskbar
				return p;
			}
		}

		public MainForm(Game game, bool park, float? overrideScale)
		{
			this.game = game;
			live = park;
			Theme.InitScale(DetectScale(overrideScale));
			status.Font = Theme.Body;
			emblem = Theme.Picture("GeneralsSX_256.png");
			scene = Theme.Picture("CameraPreview.jpg");
			if (scene != null) sceneHalf = Theme.Scaled(scene, scene.Width / 2, scene.Height / 2);

			settings = new Settings(game.F("Contra_S\\Launcher\\launcher.ini"));
			if (park) game.ParkVanillaOptions();
			options = new OptionsIni(!park && !File.Exists(game.F("Contra_S\\Launcher\\options_swapped.flag")) && File.Exists(game.D("Options_CTR.ini"))
				? game.D("Options_CTR.ini") : game.D("Options.ini"));

			Text = "Generals SX";
			FormBorderStyle = FormBorderStyle.None;
			StartPosition = FormStartPosition.CenterScreen;
			AutoScaleMode = AutoScaleMode.None;
			ClientSize = new Size(Theme.S(BaseW), Theme.S(BaseH));
			BackColor = Theme.Surface;
			DoubleBuffered = true;
			try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch (Exception) { }

			WindowButton close = new WindowButton { IsClose = true, Bounds = Theme.R(BaseW - 47, 1, 46, 32), AccessibleName = "Закрити" };
			close.Click += delegate { Close(); };
			WindowButton min = new WindowButton { Bounds = Theme.R(BaseW - 93, 1, 46, 32), AccessibleName = "Згорнути" };
			min.Click += delegate { WindowState = FormWindowState.Minimized; };
			Controls.Add(close); Controls.Add(min);

			nav.Items = PageNames;
			nav.AccessibleName = "Категорії";
			nav.Bounds = Theme.R(1, 108, RailW - 1, 42 * PageNames.Length + 22);
			nav.Changed += delegate { ShowPage(nav.Selected); };
			Controls.Add(nav);

			for (int i = 0; i < pages.Length; ++i)
			{
				pages[i] = new Panel { Bounds = Theme.R(RailW, TopH, PageW - 1, BaseH - TopH - BarH), BackColor = Theme.Surface, Visible = false };
				pages[i].Controls.Add(new TextLine(Theme.Title, Theme.Ink) { Text = PageNames[i], Bounds = Theme.R(Margin0, 4, CtrlX - 20, 36) });
				pages[i].MouseDown += delegate (object o, MouseEventArgs e) { DragWindow(e, TopH + e.Y); };
				Controls.Add(pages[i]);
			}
			BuildSettings();
			BuildTools();

			status.Bounds = Theme.R(RailW + Margin0, BaseH - BarH + 16, CtrlX - 20, 48);
			status.Wrap = status.Middle = true;
			updateOffer.Bounds = Theme.R(RailW + Margin0 + CtrlX - 20 - 104, BaseH - BarH + 22, 104, 36);
			updateOffer.Visible = false;
			updateOffer.Click += delegate { OnUpdateButton(); };
			launch.Bounds = Theme.R(RailW + Margin0 + CtrlX, BaseH - BarH + 16, CtrlW, 48);
			launch.Text = "Запустити гру";
			launch.Click += delegate { StartGame(); };
			Controls.Add(updateOffer); Controls.Add(status); Controls.Add(launch);

			ShowPage(0);
			RefreshState();
			ActiveControl = launch;

			watch.Tick += delegate { RefreshState(); };
			watch.Start();
			saver.Tick += delegate { SaveNow(); };
			if (park) CheckForUpdates();
		}

		void BuildSettings()
		{
			occlusion = null;	// the last control of the quality page: until it exists there is no preset to match
			BuildScreen();
			BuildQuality();
			BuildCamera();
			BuildInterface();
			BuildSound();
			SyncEffective();
		}

		/// After a game: its own options menu writes the same Options.ini.
		void ReadAgain()
		{
			SaveNow();
			for (int i = PScreen; i <= PSound; ++i)
				while (pages[i].Controls.Count > 1) pages[i].Controls[1].Dispose();	// [0] is the title
			BuildSettings();
		}

		void ShowPage(int page) { for (int i = 0; i < pages.Length; ++i) pages[i].Visible = i == page; }

		// ---------------------------------------------------------------- rows

		Row AddRow(int page, ref int y, int height, string title, string hint, Widget control)
		{
			control.Bounds = Theme.R(CtrlX, (height - 36) / 2, CtrlW, 36);
			Row r = new Row(title, hint, control) { Bounds = Theme.R(Margin0, y, ContentW, height) };
			pages[page].Controls.Add(r);
			y += height;
			return r;
		}

		/// Runs a change of a setting and says how it went.
		void Apply(Action change)
		{
			try { change(); Note(game.Running() ? "Збережено. Гра врахує це після перезапуску." : "Збережено."); }
			catch (Exception ex) { Note("Не вдалося зберегти: " + ex.Message, true); }
		}

		Segmented Choice(string[] names, int selected, Action<int> set)
		{
			Segmented s = new Segmented { Options = names, Selected = selected };
			s.Changed += delegate { Apply(delegate { set(s.Selected); settings.Save(); }); };
			return s;
		}

		Toggle Switch(bool on, bool showState, Action<bool> set)
		{
			Toggle t = new Toggle { On = on, ShowState = showState };
			t.Changed += delegate { Apply(delegate { set(t.On); settings.Save(); }); };
			return t;
		}

		/// Sliders and the camera write once they have come to rest.
		void Later(string key, Action write) { unsaved[key] = write; saver.Stop(); saver.Start(); }
		void SaveNow()
		{
			saver.Stop();
			if (unsaved.Count == 0 || shotOnly) return;
			Action[] all = unsaved.Values.ToArray();
			unsaved.Clear();
			Apply(delegate { foreach (Action a in all) a(); });
		}

		const string NoOptions = "З'явиться після першого запуску гри";
		static string YesNo(bool v) { return v ? "yes" : "no"; }

		// ---------------------------------------------------------------- Екран

		Segmented display, renderer;
		Row gammaRow, rendererRow;

		void BuildScreen()
		{
			int y = HeadH;
			const int h = 60;
			display = Choice(new[] { "Повний екран", "Без рамки", "У вікні" }, settings.Get("Borderless") ? 1 : settings.Get("Windowed") ? 2 : 0,
				i => { settings.Set("Borderless", i == 1); settings.Set("Windowed", i == 2); SyncEffective(); });
			AddRow(PScreen, ref y, h, "Режим екрана", null, display);

			string[] modes = DisplayModes();
			string res = (options.Get("Resolution") ?? "").Replace(' ', '×');
			if (res.Length > 0 && Array.IndexOf(modes, res) < 0) modes = modes.Concat(new[] { res }).ToArray();
			DropList resolution = new DropList { Items = modes, Selected = Array.IndexOf(modes, res), Empty = options.Exists ? "Виберіть" : "" };
			resolution.Changed += delegate { Apply(delegate { options.Set("Resolution", modes[resolution.Selected].Replace('×', ' ')); SyncEffective(); }); };
			AddRow(PScreen, ref y, h, "Роздільність", options.Exists ? null : NoOptions, resolution).Allow(options.Exists);

			string[] fps = { "60", "90", "120", "144", "160", "240", "0" };
			string cur = options.Get("MaxRenderFps") ?? "160";
			if (Array.IndexOf(fps, cur) < 0) fps = new[] { cur }.Concat(fps).ToArray();
			DropList limit = new DropList { Items = fps.Select(f => f == "0" ? "Без обмеження" : f).ToArray(), Selected = Array.IndexOf(fps, cur) };
			limit.Changed += delegate { Apply(delegate { options.Set("MaxRenderFps", fps[limit.Selected]); }); };
			AddRow(PScreen, ref y, h, "Кадрів за секунду, не більше", options.Exists ? "Діє в бою, швидкість гри не змінює" : NoOptions, limit).Allow(options.Exists);

			if (!Game.DX11Supported()) game.SetFlag("DX11", false);
			renderer = Choice(new[] { "DirectX 11", "DirectX 8" }, game.Flag("DX11") ? 0 : 1, i => { game.SetFlag("DX11", i == 0); SyncEffective(); });
			if (!Game.DX11Supported()) renderer.Locked = 0;
			rendererRow = AddRow(PScreen, ref y, h, "Графічний рушій", null, renderer);

			Slider gamma = new Slider { Min = 30, Max = 100, Step = 5, Value = Number(options.Get("Gamma"), 50) };
			gamma.Changed += delegate { Later("Gamma", delegate { options.Set("Gamma", gamma.Value.ToString()); }); };
			gammaRow = AddRow(PScreen, ref y, h, "Яскравість", null, gamma);
		}

		static int Number(string s, int fallback) { int v; return int.TryParse(s, out v) ? v : fallback; }

		/// Rows whose effect depends on another setting.
		void SyncEffective()
		{
			bool dx11 = renderer.Selected == 0, full = display.Selected == 0;
			string failed = dx11 ? game.DX11Failed() : null;
			rendererRow.Explain(renderer.Locked == 0 ? "Цей комп'ютер не підтримує DirectX 11" : failed ?? "DirectX 11 швидший, DirectX 8 запасний", failed != null ? Theme.Warning : Theme.Muted);
			bool gamma = dx11 || full;
			gammaRow.Allow(options.Exists && gamma);
			gammaRow.Explain(!options.Exists ? NoOptions : gamma ? null : "З DirectX 8 діє лише на повному екрані", Theme.Muted);
			MatchPreset();
			Size mode = GameSize();
			int screen = Screen.PrimaryScreen.Bounds.Width;
			camera.ScreenPx = display.Selected == 2 && mode.Width > 0 ? Math.Min(mode.Width, screen) : screen;
			camera.Invalidate();
		}

		Size GameSize()
		{
			string[] p = (options.Get("Resolution") ?? "").Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
			return p.Length == 2 ? new Size(Number(p[0], 0), Number(p[1], 0)) : Size.Empty;
		}

		// ---------------------------------------------------------------- Якість

		Segmented preset, textures, shadows, filter, smoothing;
		Slider particles;
		Toggle heat, anim, clouds, occlusion;
		TextLine presetNote;

		// { TextureReduction, shadows (0 volumes, 1 decals, 2 off), particles, smoothing, filter, anisotropy, heat, animations, clouds, occlusion }
		static readonly int[][] Presets = {
			new[] { 2, 2, 1000, 0, 0, 0, 0, 0, 0, 0 },
			new[] { 2, 1, 1500, 0, 0, 0, 0, 0, 0, 1 },
			new[] { 1, 1, 2500, 0, 1, 0, 0, 1, 1, 1 },
			new[] { 0, 0, 4000, 1, 2, 4, 1, 1, 1, 1 },
			new[] { 0, 0, 5000, 3, 2, 8, 1, 1, 1, 1 } };

		void BuildQuality()
		{
			int y = HeadH;
			const int h = 48;
			Panel page = pages[PQuality];
			bool has = options.Exists;

			presetNote = new TextLine(Theme.Body, Theme.Muted) { AlignRight = true, Bounds = Theme.R(Margin0 + CtrlX, 6, CtrlW, 36) };
			page.Controls.Add(presetNote);
			preset = new Segmented { Options = new[] { "Дуже низька", "Низька", "Середня", "Висока", "Дуже висока" }, Bounds = Theme.R(Margin0, y, ContentW, 40), Enabled = has, AccessibleName = "Загальна якість" };
			preset.Changed += delegate { Apply(delegate { UsePreset(Presets[preset.Selected]); }); };
			page.Controls.Add(preset);
			y += 50;

			textures = Detail(new[] { "Висока", "Середня", "Низька" }, Math.Max(0, Math.Min(2, Number(options.Get("TextureReduction"), 0))),
				i => options.SetCustomGraphics("TextureReduction", i.ToString()));
			AddRow(PQuality, ref y, h, "Текстури", null, textures).Allow(has);

			shadows = Detail(new[] { "Об'ємні", "Прості", "Вимкнено" }, options.GetBool("UseShadowVolumes", true) ? 0 : options.GetBool("UseShadowDecals", true) ? 1 : 2, SetShadows);
			AddRow(PQuality, ref y, h, "Тіні", "Прості або вимкнені додають кадрів у великих боях", shadows).Allow(has);

			string tf = options.Get("TextureFilter") ?? "Bilinear";
			filter = Detail(new[] { "Білінійна", "Трилінійна", "Анізотропна" }, tf.Equals("Anisotropic", StringComparison.OrdinalIgnoreCase) ? 2 : tf.Equals("Trilinear", StringComparison.OrdinalIgnoreCase) ? 1 : 0,
				i => SetFilter(i, 0));
			AddRow(PQuality, ref y, h, "Фільтрація текстур", null, filter).Allow(has);

			int aa = Number(options.Get("AntiAliasing"), 0);
			smoothing = Detail(new[] { "Вимкнено", "2×", "4×", "8×" }, aa == 8 ? 3 : aa == 4 ? 2 : aa == 2 ? 1 : 0, SetSmoothing);
			AddRow(PQuality, ref y, h, "Згладжування країв", null, smoothing).Allow(has);

			particles = new Slider { Min = 1000, Max = 5000, Step = 500, Value = Number(options.Get("MaxParticleCount"), 4000) };
			particles.Changed += delegate { MatchPreset(); Later("Particles", delegate { options.SetCustomGraphics("MaxParticleCount", particles.Value.ToString()); }); };
			AddRow(PQuality, ref y, h, "Частинок у кадрі, не більше", "Дим, вогонь, вибухи", particles).Allow(has);

			// On/off settings stand in two columns; the right one starts where the control column does.
			y += 16;
			TextLine l = new TextLine(Theme.Strong, Theme.Ink) { Text = "Ефекти", Bounds = Theme.R(Margin0, y, CtrlX - 40, 24) };
			TextLine r = new TextLine(Theme.Strong, Theme.Ink) { Text = "Карта й будівлі", Bounds = Theme.R(Margin0 + CtrlX, y, CtrlW, 24) };
			page.Controls.Add(l); page.Controls.Add(r);
			y += 26;
			int ly = y, ry = y;
			heat = Half(ref ly, false, "Марево від вогню й вибухів", options.GetBool("HeatEffects", true), has, on => options.SetCustomGraphics("HeatEffects", YesNo(on)));
			anim = Half(ref ly, false, "Додаткові анімації", options.GetBool("ExtraAnimations", true), has, on => options.SetCustomGraphics("ExtraAnimations", YesNo(on)));
			clouds = Half(ref ly, false, "Тіні хмар і світло на землі", options.GetBool("UseCloudMap", true), has, SetClouds);
			occlusion = Half(ref ly, false, "Силуети юнітів за будівлями", options.GetBool("BuildingOcclusion", true), has, on => options.SetCustomGraphics("BuildingOcclusion", YesNo(on)));
			Half(ref ry, true, "Туман на картах", settings.Get("Fog"), true, on => settings.Set("Fog", on));
			Half(ref ry, true, "Ефекти води", settings.Get("WaterEffects"), true, on => settings.Set("WaterEffects", on));
			Half(ref ry, true, "Дрібні деталі будівель", settings.Get("ExtraBuildingProps"), true, on => settings.Set("ExtraBuildingProps", on));
		}

		Segmented Detail(string[] names, int selected, Action<int> set) { return Choice(names, selected, i => { MatchPreset(); set(i); }); }

		Toggle Half(ref int y, bool right, string title, bool on, bool allowed, Action<bool> set)
		{
			int w = right ? CtrlW : CtrlX - 40;
			Toggle t = Switch(on, false, v => { MatchPreset(); set(v); });
			t.Bounds = Theme.R(w - 42, 4, 42, 28);
			Row row = new Row(title, null, t) { Bounds = Theme.R(Margin0 + (right ? CtrlX : 0), y, w, 37) };
			row.Allow(allowed);
			pages[PQuality].Controls.Add(row);
			y += 37;
			return t;
		}

		void SetShadows(int i) { options.SetCustomGraphics("UseShadowVolumes", YesNo(i == 0)); options.SetCustomGraphics("UseShadowDecals", YesNo(i <= 1)); }
		void SetSmoothing(int i) { options.Set("AntiAliasing", i == 0 ? "0" : (1 << i).ToString()); }
		void SetClouds(bool on) { options.SetCustomGraphics("UseCloudMap", YesNo(on)); options.SetCustomGraphics("UseLightMap", YesNo(on)); }
		void SetFilter(int i, int anisotropy)
		{
			options.Set("TextureFilter", i == 2 ? "Anisotropic" : i == 1 ? "Trilinear" : "Bilinear");
			if (anisotropy > 0) options.Set("AnisotropyLevel", anisotropy.ToString());
			else if (i == 2 && string.IsNullOrEmpty(options.Get("AnisotropyLevel"))) options.Set("AnisotropyLevel", "4");
		}

		void UsePreset(int[] d)
		{
			unsaved.Remove("Particles");
			textures.Selected = d[0]; shadows.Selected = d[1]; particles.Value = d[2]; smoothing.Selected = d[3]; filter.Selected = d[4];
			heat.On = d[6] == 1; anim.On = d[7] == 1; clouds.On = d[8] == 1; occlusion.On = d[9] == 1;
			presetNote.Show("", Theme.Muted);
			options.SetCustomGraphics("TextureReduction", d[0].ToString());
			SetShadows(d[1]);
			options.SetCustomGraphics("MaxParticleCount", d[2].ToString());
			SetSmoothing(d[3]);
			SetFilter(d[4], d[5]);
			options.SetCustomGraphics("HeatEffects", YesNo(d[6] == 1));
			options.SetCustomGraphics("ExtraAnimations", YesNo(d[7] == 1));
			SetClouds(d[8] == 1);
			options.SetCustomGraphics("BuildingOcclusion", YesNo(d[9] == 1));
		}

		/// Lights the preset the details add up to.
		void MatchPreset()
		{
			if (occlusion == null) return;
			int found = Array.FindIndex(Presets, d => textures.Selected == d[0] && shadows.Selected == d[1] && particles.Value == d[2] &&
				smoothing.Selected == d[3] && filter.Selected == d[4] &&
				heat.On == (d[6] == 1) && anim.On == (d[7] == 1) && clouds.On == (d[8] == 1) && occlusion.On == (d[9] == 1));
			preset.Selected = found;
			presetNote.Show(!options.Exists ? NoOptions : found < 0 ? "Власний набір" : "", Theme.Muted);
		}

		// ---------------------------------------------------------------- Камера

		CameraPane camera;

		void BuildCamera()
		{
			const int PicH = 424;
			Panel page = pages[PCamera];
			camera = new CameraPane(scene, sceneHalf) { Bounds = Theme.R(Margin0, HeadH, ContentW, PicH), AccessibleName = "Висота камери" };
			// The game takes CameraHeight only together with the height of its own GameData it was set against.
			int own = game.StandardCameraHeight(Number(options.Get("CameraHeightIni"), 403));
			int saved = Number(options.Get("CameraHeightIni"), 0) == own ? Number(options.Get("CameraHeight"), 0) : 0;
			camera.Value = saved > 0 && saved != own ? CameraPane.Clamp(saved) : CameraPane.Standard;	// Contra's own height was the standard before
			camera.Enabled = options.Exists;
			Action write = delegate { options.Set("CameraHeight", camera.Value.ToString()); options.Set("CameraHeightIni", own.ToString()); };
			// Never set, or set outside the range (an older launcher, the slider in the game's own menu).
			if (live && options.Exists && saved != camera.Value) try { write(); } catch (Exception) { }
			page.Controls.Add(camera);

			const int y = HeadH + PicH + 18;
			TextLine number = new TextLine(Theme.Number, Theme.Ink) { Bounds = Theme.R(Margin0, y, 92, 48) };
			TextLine fact = new TextLine(Theme.Strong, Theme.Ink) { Bounds = Theme.R(Margin0 + 100, y + 2, 460, 22) };
			TextLine hint = new TextLine(Theme.Small, Theme.Muted) { Bounds = Theme.R(Margin0 + 100, y + 24, 460, 38), Wrap = true };
			PushButton reset = new PushButton { Text = "Повернути стандартну", Bounds = Theme.R(Margin0 + ContentW - 184, y + 6, 184, 36) };
			page.Controls.Add(number); page.Controls.Add(fact); page.Controls.Add(hint); page.Controls.Add(reset);
			hint.Text = options.Exists ? "Юніти тут такого ж розміру, як у грі на вашому екрані. Тягніть повзунок або крутіть колесо миші. Окремі карти змінюють висоту самі."
				: "Висоту можна буде змінити після першого запуску гри: тоді з'явиться файл налаштувань.";

			Action show = delegate
			{
				number.Text = camera.Value.ToString();
				double area = Math.Pow(camera.Value / (double)CameraPane.Standard, 2);
				fact.Text = camera.Value == CameraPane.Standard ? "Стандартна висота"
					: string.Format(Uk, "Видно на {0:0}% {1} поля, ніж зі стандартною", Math.Abs(area - 1) * 100, area > 1 ? "більше" : "менше");
				reset.Enabled = options.Exists && camera.Value != CameraPane.Standard;
			};
			camera.Changed += delegate
			{
				show();
				Later("Camera", write);
			};
			reset.Click += delegate { camera.Pick(CameraPane.Standard); };
			show();
		}

		static readonly System.Globalization.CultureInfo Uk = new System.Globalization.CultureInfo("uk-UA");

		// ---------------------------------------------------------------- Інтерфейс, Мова і звук

		void BuildInterface()
		{
			int y = HeadH;
			const int h = 60;
			AddRow(PInterface, ref y, h, "Панель керування", null, Choice(new[] { "Pro", "Contra", "Стандартна" }, settings.Get("ControlBarPro") ? 0 : settings.Get("ControlBarStandard") ? 2 : 1,
				i => { settings.Set("ControlBarPro", i == 0); settings.Set("ControlBarContra", i == 1); settings.Set("ControlBarStandard", i == 2); }));
			AddRow(PInterface, ref y, h, "Іконки юнітів", null, Choice(new[] { "Чіткі (HD)", "Стандартні" }, settings.Get("CameosDouble") ? 0 : 1,
				i => { settings.Set("CameosDouble", i == 0); settings.Set("CameosStandard", i == 1); }));
			AddRow(PInterface, ref y, h, "Портрети генералів", null, Choice(new[] { "Звичайні", "Кумедні" }, settings.Get("GenPicGoo") ? 1 : 0,
				i => { settings.Set("GenPicGoo", i == 1); settings.Set("GenPicDef", i == 0); }));
			AddRow(PInterface, ref y, h, "Гарячі клавіші", null, Choice(new[] { "Leikeze", "Оригінальні" }, settings.Get("LeikezeHotkeys") ? 0 : 1,
				i => { settings.Set("LeikezeHotkeys", i == 0); settings.Set("LegacyHotkeys", i == 1); }));
			AddRow(PInterface, ref y, h, "Швидкий старт", "Без роликів і без живого фону в меню", Switch(settings.Get("Quickstart"), true, on => settings.Set("Quickstart", on)));
		}

		void BuildSound()
		{
			int y = HeadH;
			const int h = 60;
			AddRow(PSound, ref y, h, "Мова гри", null, Choice(new[] { "Українська", "English" }, settings.Get("LangRU") ? 0 : 1,
				i => { settings.Set("LangRU", i == 0); settings.Set("LangEN", i == 1); }));
			AddRow(PSound, ref y, h, "Озвучка юнітів", "Рідні мови: кожна армія говорить своєю", Choice(new[] { "Англійська", "Рідні мови" }, settings.Get("VoNew") ? 1 : 0,
				i => { settings.Set("VoNew", i == 1); settings.Set("VoStandard", i == 0); }));
			AddRow(PSound, ref y, h, "Музика", null, Choice(new[] { "Звичайна", "Покращена", "The Score" }, settings.Get("MusicTheScore") ? 2 : settings.Get("MusicNew") ? 1 : 0,
				i => { settings.Set("MusicStandard", i == 0); settings.Set("MusicNew", i == 1); settings.Set("MusicTheScore", i == 2); }));
			AddRow(PSound, ref y, h, "Фільтр лайки в чаті", null, Switch(settings.Get("LangF"), true, on => settings.Set("LangF", on)));
		}

		// ---------------------------------------------------------------- Інструменти

		Row updateRow;
		readonly PushButton updateButton = new PushButton();
		readonly ProgressLine updateBar = new ProgressLine { Visible = false };

		PushButton Tool(string text, Action run) { PushButton b = new PushButton { Text = text }; b.Click += delegate { run(); }; return b; }

		void BuildTools()
		{
			int y = HeadH;
			const int h = 60;
			AddRow(PTools, ref y, h, "Папка гри", null, Tool("Відкрити", delegate { Open(game.Dir); }));
			AddRow(PTools, ref y, h, "Збереження, повтори й налаштування", null, Tool("Відкрити", delegate { Open(game.DataDir); }));
			AddRow(PTools, ref y, h, "Редактор карт WorldBuilder", "Windows запитає дозвіл адміністратора", Tool("Запустити", StartWorldBuilder));
			AddRow(PTools, ref y, h, "Швидкість останньої гри", "Звіт про кадри й навантаження", Tool("Показати звіт", OpenProfilerReport));
			updateButton.Click += delegate { OnUpdateButton(); };
			updateRow = AddRow(PTools, ref y, h, "Оновлення", null, updateButton);
			updateBar.Bounds = updateButton.Bounds;
			updateRow.Controls.Add(updateBar);
			ShowUpdate("Ще не перевірялися", Theme.Muted, "Перевірити");
		}

		ReleaseInfo latest;
		bool updateBusy, downloading;
		string updateText = "";

		bool HasUpdate { get { return latest != null && latest.Version > GitHubUpdater.ParseVersion(game.ModVersion()); } }

		void ShowUpdate(string text, Color color, string button)
		{
			updateText = text;
			updateRow.Explain(text, color);
			updateButton.Text = button;
			updateButton.Enabled = !updateBusy;
			updateButton.Visible = !downloading;
			updateBar.Visible = downloading;
		}

		void OnUI(Action a)
		{
			try { if (!IsDisposed && IsHandleCreated) BeginInvoke(a); } catch (Exception) { }
		}

		void OnUpdateButton()
		{
			if (updateBusy) return;
			if (!HasUpdate) { CheckForUpdates(); return; }
			if (game.Running()) { Note("Закрийте гру перед оновленням.", true); return; }
			StartUpdate(latest);
		}

		void CheckForUpdates()
		{
			if (updateBusy) return;
			updateBusy = true;
			ShowUpdate("Перевіряю…", Theme.Muted, "Перевірити");
			Thread t = new Thread(delegate ()
			{
				ReleaseInfo rel = null;
				string err = null;
				try { rel = GitHubUpdater.CheckLatest(); }
				catch (WebException ex)
				{
					HttpWebResponse r = ex.Response as HttpWebResponse;
					err = r != null && (int)r.StatusCode == 404 ? "Випусків на GitHub ще немає" : "Немає зв'язку з GitHub";
				}
				catch (Exception) { err = "Не вдалося перевірити"; }
				OnUI(delegate
				{
					updateBusy = false;
					latest = err == null ? rel : null;
					if (err != null) ShowUpdate(err, Theme.Warning, "Перевірити ще раз");
					else if (HasUpdate) ShowUpdate("Є версія " + rel.VersionText + (rel.AssetSize > 0 ? string.Format(Uk, ", {0:0} МБ", Math.Max(1, rel.AssetSize / 1048576.0)) : ""), Theme.Accent, "Оновити");
					else ShowUpdate("Встановлено найновішу версію", Theme.Muted, "Перевірити");
					RefreshState();
				});
			});
			t.IsBackground = true;
			t.Start();
		}

		void StartUpdate(ReleaseInfo rel)
		{
			updateBusy = downloading = true;
			updateBar.Percent = 0;
			ShowUpdate("Готую оновлення…", Theme.Ink, "Оновити");
			RefreshState();
			Thread t = new Thread(delegate ()
			{
				string msg = "";
				bool ok = false, restart = false;
				try
				{
					ok = GitHubUpdater.DownloadAndApply(game, rel, delegate (int pct, string text)
					{
						OnUI(delegate { updateBar.Percent = pct; ShowUpdate(text, Theme.Ink, "Оновити"); RefreshState(); });
					}, out msg, out restart);
				}
				catch (Exception ex) { ok = false; msg = "Помилка оновлення: " + ex.Message; }
				OnUI(delegate
				{
					updateBusy = downloading = false;
					if (ok) ShowUpdate(msg, Theme.Muted, "Перевірити"); else ShowUpdate("Не вдалося оновити", Theme.Error, "Спробувати ще раз");
					if (ok && restart) Close(); else Note(msg, !ok);
				});
			});
			t.IsBackground = true;
			t.Start();
		}

		// ---------------------------------------------------------------- screen modes

		[StructLayout(LayoutKind.Sequential, CharSet = CharSet.Auto)]
		struct DEVMODE
		{
			[MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string dmDeviceName;
			public short dmSpecVersion, dmDriverVersion, dmSize, dmDriverExtra;
			public int dmFields, dmPositionX, dmPositionY, dmDisplayOrientation, dmDisplayFixedOutput;
			public short dmColor, dmDuplex, dmYResolution, dmTTOption, dmCollate;
			[MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string dmFormName;
			public short dmLogPixels;
			public int dmBitsPerPel, dmPelsWidth, dmPelsHeight, dmDisplayFlags, dmDisplayFrequency;
			public int dmICMMethod, dmICMIntent, dmMediaType, dmDitherType, dmReserved1, dmReserved2, dmPanningWidth, dmPanningHeight;
		}
		[DllImport("user32.dll", CharSet = CharSet.Auto)] static extern bool EnumDisplaySettings(string device, int mode, ref DEVMODE dm);

		static string[] DisplayModes()
		{
			List<Size> sizes = new List<Size>();
			DEVMODE dm = new DEVMODE();
			dm.dmSize = (short)Marshal.SizeOf(typeof(DEVMODE));
			for (int i = 0; EnumDisplaySettings(null, i, ref dm); ++i)
				if (dm.dmPelsWidth >= 800 && dm.dmBitsPerPel >= 32 && !sizes.Contains(new Size(dm.dmPelsWidth, dm.dmPelsHeight)))
					sizes.Add(new Size(dm.dmPelsWidth, dm.dmPelsHeight));
			return sizes.OrderByDescending(s => s.Width).ThenByDescending(s => s.Height).Select(s => s.Width + "×" + s.Height).ToArray();
		}

		// ---------------------------------------------------------------- state line and launch

		string note;
		bool noteIsError;
		DateTime noteTime;
		void Note(string text, bool error = false) { note = text; noteIsError = error; noteTime = DateTime.Now; RefreshState(); }

		/// The bar speaks only when there is something to say.
		void RefreshState()
		{
			bool running = game.Running(), old = Game.Running("Contra_Launcher"), missing = !File.Exists(game.F("generals.ctr"));
			if (!running && gameStarted && (DateTime.Now - startTime).TotalSeconds > 8)
			{
				gameStarted = false;
				WindowState = FormWindowState.Normal;
				Activate();
				ReadAgain();
			}
			launch.Enabled = !running && !old && !missing && !downloading;
			launch.Text = running ? "Гра працює" : downloading ? "Оновлюю…" : "Запустити гру";
			bool fresh = note != null && (DateTime.Now - noteTime).TotalSeconds < (noteIsError ? 15 : 4);
			bool offer = false;
			if (fresh) status.Show(note, noteIsError ? Theme.Error : Theme.Muted);
			else if (downloading) status.Show(updateText, Theme.Ink);
			else if (old) status.Show("Відкритий старий лаунчер Contra. Закрийте його, щоб запустити гру.", Theme.Error);
			else if (missing) status.Show("У папці гри немає файлу generals.ctr. Перевстановіть Generals SX.", Theme.Error);
			else if (HasUpdate && !running) { status.Show("Є оновлення " + latest.VersionText, Theme.Ink); offer = true; }
			else status.Show("", Theme.Muted);
			if (updateOffer.Visible != offer)
			{
				updateOffer.Visible = offer;
				status.Width = Theme.S(CtrlX - 20 - (offer ? 120 : 0));
			}
		}

		DateTime startTime;

		void StartGame()
		{
			if (game.Running()) { RefreshState(); return; }
			try
			{
				SaveNow();
				settings.Save();
				game.SetFlag("LogicParallel", true);	// a game older than 2026-12-15 runs its logic on the second core only with it
				game.EnableParts(settings);
				game.InstallExe();
				string modeArg = settings.Get("Borderless") ? "-borderless " : settings.Get("Windowed") ? "-win " : "";
				string args = modeArg + (settings.Get("Quickstart") ? "-quickstart -nologo" : "");
				ProcessStartInfo psi = new ProcessStartInfo(game.F("generals.exe"), args.Trim());
				psi.WorkingDirectory = game.Dir;
				psi.UseShellExecute = true;
				Process.Start(psi);
				gameStarted = true;
				startTime = DateTime.Now;
				WindowState = FormWindowState.Minimized;
				Note("Запускаю гру…");
			}
			catch (System.ComponentModel.Win32Exception ex)
			{
				game.ResetAll();
				Note(ex.NativeErrorCode == 1223 ? "Запуск скасовано." : "Гра не запустилася: " + ex.Message, true);
			}
			catch (Exception ex)
			{
				game.ResetAll();
				Note("Гра не запустилася: " + ex.Message, true);
			}
		}

		void StartWorldBuilder()
		{
			string exe = File.Exists(game.F("WorldBuilder_Ctr.exe")) ? game.F("WorldBuilder_Ctr.exe") : game.F("WorldBuilder.exe");
			if (!File.Exists(exe)) { Note("У папці гри немає WorldBuilder.", true); return; }
			try
			{
				game.EnableParts(settings);
				ProcessStartInfo psi = new ProcessStartInfo(exe);
				psi.WorkingDirectory = game.Dir;
				psi.UseShellExecute = true;
				psi.Verb = "runas";
				Process.Start(psi);
				Note("WorldBuilder запущено.");
			}
			catch (Exception ex) { Note("WorldBuilder не запустився: " + ex.Message, true); }
		}

		void OpenProfilerReport()
		{
			string bat = game.F("Contra_S\\Звіт_після_гри.bat");
			if (File.Exists(bat))
			{
				try
				{
					ProcessStartInfo psi = new ProcessStartInfo(bat);
					psi.WorkingDirectory = game.Dir;
					psi.UseShellExecute = true;
					Process.Start(psi);
				}
				catch (Exception ex) { Note(ex.Message, true); }
				return;
			}
			string profDir = game.F("Contra_S\\Profiler");
			if (Directory.Exists(profDir)) Open(profDir);
			else Note("Звітів ще немає: вони з'являються після бою.", true);
		}

		void Open(string dir)
		{
			if (!Directory.Exists(dir)) { Note("Папки ще немає: її створить гра під час першого запуску.", true); return; }
			try { Process.Start("explorer.exe", "\"" + dir + "\""); }
			catch (Exception ex) { Note(ex.Message, true); }
		}

		// ---------------------------------------------------------------- window

		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			Theme.Fill(g, Theme.Rail, 0, 0, Theme.S(RailW), ClientSize.Height);
			if (emblem != null)
			{
				g.InterpolationMode = InterpolationMode.HighQualityBicubic;
				g.DrawImage(emblem, Theme.R(22, 34, 44, 44));
			}
			Theme.Text(g, "Generals SX", Theme.Brand, Theme.Ink, Theme.R(76, 34, RailW - 80, 44), Theme.Left);
			Theme.Fill(g, Theme.Line, Theme.S(RailW), Theme.S(BaseH - BarH), ClientSize.Width - Theme.S(RailW), Theme.Hair);
			Theme.Frame(g, Theme.Line, ClientRectangle, 1);
			base.OnPaint(e);
		}

		void DragWindow(MouseEventArgs e, int y) { if (y <= Theme.S(TopH + HeadH)) DragByMouse(this, e); }

		internal static void DragByMouse(Form form, MouseEventArgs e)
		{
			if (e.Button != MouseButtons.Left) return;
			ReleaseCapture();
			SendMessage(form.Handle, 0xA1, (IntPtr)2, IntPtr.Zero);	// WM_NCLBUTTONDOWN, HTCAPTION
		}
		protected override void OnMouseDown(MouseEventArgs e) { DragWindow(e, e.Y); base.OnMouseDown(e); }

		protected override void OnFormClosing(FormClosingEventArgs e)
		{
			watch.Stop();
			if (!shotOnly)
			{
				SaveNow();
				settings.Save();
				if (!game.Running())
				{
					game.ResetAll();
					game.RestoreVanillaOptions();
				}
			}
			base.OnFormClosing(e);
		}

		/// Test: "--shot file.png [page | notice]" draws the window into a picture; no game file is touched.
		public void SaveShot(string file, int page)
		{
			shotOnly = true;
			nav.Selected = page;
			Show();
			Application.DoEvents();
			using (Bitmap bmp = new Bitmap(ClientSize.Width, ClientSize.Height))
			{
				DrawToBitmap(bmp, new Rectangle(Point.Empty, ClientSize));
				bmp.Save(file, ImageFormat.Png);
			}
			Close();
		}
	}

	/// A message before the main window exists: the same rail, lines and button as the launcher instead of a system box.
	class NoticeWindow : Form
	{
		const int W = 500, RailW = 92, TextX = RailW + 28, TextW = W - TextX - 28, TitleY = 34, TextY = 74, BarH = 72, ButtonW = 188;
		readonly Bitmap emblem;
		readonly int barTop;

		protected override CreateParams CreateParams
		{
			get { CreateParams p = base.CreateParams; p.ClassStyle |= 0x20000; return p; }	// CS_DROPSHADOW
		}

		public NoticeWindow(string title, string text, string button, Action action)
		{
			emblem = Theme.Picture("GeneralsSX_256.png");
			Text = "Generals SX: " + title;
			FormBorderStyle = FormBorderStyle.None;
			StartPosition = FormStartPosition.CenterScreen;
			AutoScaleMode = AutoScaleMode.None;
			BackColor = Theme.Surface;
			DoubleBuffered = true;
			KeyPreview = true;
			try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch (Exception) { }

			int textH = TextRenderer.MeasureText(text, Theme.Body, new Size(Theme.S(TextW), int.MaxValue),
				TextFormatFlags.WordBreak | TextFormatFlags.NoPrefix | TextFormatFlags.NoPadding).Height;
			barTop = Theme.S(TextY) + textH + Theme.S(28);
			ClientSize = new Size(Theme.S(W), barTop + Theme.S(BarH));

			TextLine head = new TextLine(Theme.Brand, Theme.Ink) { Text = title, Bounds = Theme.R(TextX, TitleY, TextW, 30) };
			TextLine body = new TextLine(Theme.Body, Theme.Muted) { Text = text, Wrap = true, Bounds = new Rectangle(Theme.S(TextX), Theme.S(TextY), Theme.S(TextW), textH + Theme.S(4)) };
			WindowButton close = new WindowButton { IsClose = true, Bounds = Theme.R(W - 47, 1, 46, 32), AccessibleName = "Закрити" };
			close.Click += delegate { Close(); };
			PushButton ok = new PushButton { Primary = true, Text = button, Bounds = new Rectangle(Theme.S(W - 28 - ButtonW), barTop + Theme.S(16), Theme.S(ButtonW), Theme.S(40)) };
			ok.Click += delegate { if (action != null) action(); Close(); };
			Controls.Add(close); Controls.Add(head); Controls.Add(body); Controls.Add(ok);
			head.MouseDown += delegate (object o, MouseEventArgs e) { MainForm.DragByMouse(this, e); };
			body.MouseDown += delegate (object o, MouseEventArgs e) { MainForm.DragByMouse(this, e); };
			ActiveControl = ok;
		}

		protected override void OnMouseDown(MouseEventArgs e) { MainForm.DragByMouse(this, e); base.OnMouseDown(e); }
		protected override void OnKeyDown(KeyEventArgs e)
		{
			if (e.KeyCode == Keys.Escape) Close();
			base.OnKeyDown(e);
		}

		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			Theme.Fill(g, Theme.Rail, 0, 0, Theme.S(RailW), ClientSize.Height);
			if (emblem != null)
			{
				g.InterpolationMode = InterpolationMode.HighQualityBicubic;
				g.DrawImage(emblem, Theme.R(24, 30, 44, 44));
			}
			Theme.Fill(g, Theme.Line, Theme.S(RailW), barTop, ClientSize.Width - Theme.S(RailW), Theme.Hair);
			Theme.Frame(g, Theme.Line, ClientRectangle, 1);
			base.OnPaint(e);
		}

		/// Test: see "--shot".
		public void SaveShot(string file)
		{
			Show();
			Application.DoEvents();
			using (Bitmap bmp = new Bitmap(ClientSize.Width, ClientSize.Height))
			{
				DrawToBitmap(bmp, new Rectangle(Point.Empty, ClientSize));
				bmp.Save(file, ImageFormat.Png);
			}
			Close();
		}
	}

	static class Program
	{
		[DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
		[DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int cmd);
		[DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);

		/// Brings the launcher that is already open to the front. It is the oldest one: later ones only show this notice.
		static void ShowOpenLauncher()
		{
			try
			{
				Process me = Process.GetCurrentProcess();
				Process open = Process.GetProcessesByName(me.ProcessName).Where(p => p.Id != me.Id && p.SessionId == me.SessionId && p.MainWindowHandle != IntPtr.Zero)
					.OrderBy(p => p.StartTime).FirstOrDefault();
				if (open == null) return;
				if (IsIconic(open.MainWindowHandle)) ShowWindow(open.MainWindowHandle, 9);	// SW_RESTORE
				SetForegroundWindow(open.MainWindowHandle);
			}
			catch (Exception) { }	// the other launcher was closed meanwhile
		}

		static NoticeWindow AlreadyOpen()
		{
			return new NoticeWindow("Лаунчер уже відкритий", "Він в іншому вікні або згорнутий на панелі завдань.", "Показати лаунчер", ShowOpenLauncher);
		}

		[STAThread]
		static int Main(string[] args)
		{
			Application.EnableVisualStyles();
			Application.SetCompatibleTextRenderingDefault(false);

			float? scaleArg = null;
			int si = Array.IndexOf(args, "--scale");
			float parsedScale;
			if (si >= 0 && si + 1 < args.Length && float.TryParse(args[si + 1], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out parsedScale))
				scaleArg = parsedScale;

			Theme.InitScale(MainForm.DetectScale(scaleArg));

			string dir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
			for (int i = 0; i < 4 && dir != null && !File.Exists(Path.Combine(dir, "generals.ctr")); ++i) dir = Path.GetDirectoryName(dir);
			if (dir == null || !File.Exists(Path.Combine(dir, "generals.ctr")))
			{
				Application.Run(new NoticeWindow("Не знайдено папку гри", "Лаунчер має лежати в Contra_S\\Launcher у папці гри, де є файл generals.ctr.", "Зрозуміло", null));
				return 1;
			}
			Directory.SetCurrentDirectory(dir);
			Game game = new Game(dir);

			int shot = Array.IndexOf(args, "--shot");
			if (shot >= 0 && shot + 1 < args.Length)
			{
				if (shot + 2 < args.Length && args[shot + 2] == "notice") { AlreadyOpen().SaveShot(args[shot + 1]); return 0; }
				MainForm f = new MainForm(game, false, scaleArg);
				int tab = (shot + 2 < args.Length && !args[shot + 2].StartsWith("--")) ? int.Parse(args[shot + 2]) : 0;
				f.SaveShot(args[shot + 1], tab);
				return 0;
			}

			if (Process.GetProcessesByName("Contra_Launcher").Length > 0)
			{
				Application.Run(new NoticeWindow("Відкритий старий лаунчер Contra", "Закрийте його і запустіть Generals SX ще раз.", "Зрозуміло", null));
				return 0;
			}

			bool created;
			using (Mutex mutex = new Mutex(true, "ContraSXModern_Launcher", out created))
			{
				if (!created) { Application.Run(AlreadyOpen()); return 0; }
				Application.Run(new MainForm(game, true, scaleArg));
			}
			return 0;
		}
	}
}
