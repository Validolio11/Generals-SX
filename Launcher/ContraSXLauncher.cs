// Generals SX (Contra X Beta 2 on TheSuperHackers) - own launcher for Contra X Beta 2 on the TheSuperHackers engine.
// Replaces Contra_Launcher.exe (behaviour: Contra_S\Docs\Contra_launcher_features.md, design: Launcher_design.md).
// Build: Contra_S\Launcher\build.bat (csc from .NET 4, C# 5, WinForms, no external libraries).
// No hooks: it only renames Contra parts .ctr <-> .big, copies generals.ctr -> generals.exe, edits Options.ini and starts the game.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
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
[assembly: System.Reflection.AssemblyVersion("1.2.0.0")]

namespace ContraSXModern
{
	// ------------------------------------------------------------------------------------------------
	// Design tokens + DPI scaling. Every font and pixel coordinate goes through Theme.S / Theme.Sf.
	// ------------------------------------------------------------------------------------------------
	static class Theme
	{
		public static readonly Color Surface = Hex("#181C1F");
		public static readonly Color Panel = Hex("#21262A");
		public static readonly Color Card = Hex("#1C2024");
		public static readonly Color RowHover = Hex("#272D32");
		public static readonly Color Raised = Hex("#2E353B");
		public static readonly Color Line = Hex("#31373D");
		public static readonly Color LineSoft = Hex("#292F35");
		public static readonly Color LineStrong = Hex("#485159");
		public static readonly Color Ink = Hex("#EFECE2");
		public static readonly Color Muted = Hex("#959A96");
		public static readonly Color Dim = Hex("#6B706E");
		public static readonly Color Amber = Hex("#DBA22B");
		public static readonly Color AmberBright = Hex("#F0BE4C");
		public static readonly Color AmberDeep = Hex("#BA8219");
		public static readonly Color AmberHover = Hex("#F6CB63");
		public static readonly Color Success = Hex("#6EA84F");
		public static readonly Color Danger = Hex("#D45B42");

		public static float Scale = 1.0f;
		public static float CutLarge { get { return 8f * Scale; } }
		public static float CutSmall { get { return 4f * Scale; } }

		public static Font Title;
		public static Font Launch;
		public static Font Section;
		public static Font Group;
		public static Font Tab;
		public static Font TabActive;
		public static Font Body;
		public static Font BodyBold;
		public static Font Small;
		public static Font Mono;

		static readonly string DisplayFace = FontExists("Bahnschrift") ? "Bahnschrift" : "Segoe UI";

		static Theme()
		{
			InitScale(1.0f);
		}

		public static void InitScale(float scale)
		{
			Scale = Math.Max(0.75f, Math.Min(2.5f, scale));
			Title = new Font(DisplayFace, 27f * Scale, FontStyle.Bold, GraphicsUnit.Pixel);
			Launch = new Font(DisplayFace, 20f * Scale, FontStyle.Bold, GraphicsUnit.Pixel);
			Section = new Font(DisplayFace, 16f * Scale, FontStyle.Bold, GraphicsUnit.Pixel);
			Group = new Font(DisplayFace, 11.5f * Scale, FontStyle.Bold, GraphicsUnit.Pixel);
			Tab = new Font(DisplayFace, 15f * Scale, FontStyle.Regular, GraphicsUnit.Pixel);
			TabActive = new Font(DisplayFace, 15f * Scale, FontStyle.Bold, GraphicsUnit.Pixel);
			Body = new Font("Segoe UI", 13.5f * Scale, FontStyle.Regular, GraphicsUnit.Pixel);
			BodyBold = new Font("Segoe UI", 13.5f * Scale, FontStyle.Bold, GraphicsUnit.Pixel);
			Small = new Font("Segoe UI", 11.8f * Scale, FontStyle.Regular, GraphicsUnit.Pixel);
			Mono = new Font(DisplayFace, 13.5f * Scale, FontStyle.Regular, GraphicsUnit.Pixel);
		}

		public static int S(int px) { return (int)Math.Round(px * Scale); }
		public static float Sf(float px) { return px * Scale; }

		static Color Hex(string s) { return ColorTranslator.FromHtml(s); }

		static bool FontExists(string name)
		{
			using (InstalledFontCollection fonts = new InstalledFontCollection())
				return fonts.Families.Any(f => f.Name == name);
		}

		/// Rectangle with the top-left and bottom-right corners cut: the signature shape of Generals SX.
		public static GraphicsPath Chamfer(RectangleF r, float cut)
		{
			GraphicsPath p = new GraphicsPath();
			p.AddPolygon(new PointF[] {
				new PointF(r.Left + cut, r.Top), new PointF(r.Right, r.Top), new PointF(r.Right, r.Bottom - cut),
				new PointF(r.Right - cut, r.Bottom), new PointF(r.Left, r.Bottom), new PointF(r.Left, r.Top + cut) });
			return p;
		}

		public static void Prepare(Graphics g)
		{
			g.SmoothingMode = SmoothingMode.AntiAlias;
			g.TextRenderingHint = TextRenderingHint.ClearTypeGridFit;
			g.InterpolationMode = InterpolationMode.HighQualityBicubic;
		}

		public static void Text(Graphics g, string s, Font f, Color c, Rectangle r, TextFormatFlags flags)
		{
			TextRenderer.DrawText(g, s, f, r, c, flags | TextFormatFlags.NoPadding);
		}

		public static Bitmap LoadEmblem()
		{
			try
			{
				Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("GeneralsSX_256.png");
				if (s != null) using (s) return new Bitmap(s);
			}
			catch (Exception) { }
			try
			{
				string local = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "GeneralsSX_256.png");
				if (File.Exists(local)) return new Bitmap(local);
			}
			catch (Exception) { }
			return null;
		}
	}

	// ------------------------------------------------------------------------------------------------
	// Controls. All of them paint themselves with Theme and scale cleanly with Theme.Scale.
	// ------------------------------------------------------------------------------------------------
	class Widget : Control
	{
		protected bool Hover;
		protected bool Pressed;
		public Widget()
		{
			SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint |
				ControlStyles.ResizeRedraw | ControlStyles.SupportsTransparentBackColor, true);
			BackColor = Theme.Panel;
			ForeColor = Theme.Ink;
			Cursor = Cursors.Hand;
		}
		protected override void OnMouseEnter(EventArgs e) { Hover = true; Invalidate(); base.OnMouseEnter(e); }
		protected override void OnMouseLeave(EventArgs e) { Hover = false; Pressed = false; Invalidate(); base.OnMouseLeave(e); }
		protected override void OnMouseDown(MouseEventArgs e) { if (e.Button == MouseButtons.Left) { Pressed = true; Invalidate(); } base.OnMouseDown(e); }
		protected override void OnMouseUp(MouseEventArgs e) { if (Pressed) { Pressed = false; Invalidate(); } base.OnMouseUp(e); }
		protected override void OnEnabledChanged(EventArgs e) { Cursor = Enabled ? Cursors.Hand : Cursors.Default; Invalidate(); base.OnEnabledChanged(e); }
	}

	/// The one primary action: "ЗАПУСТИТИ ГРУ".
	class LaunchButton : Widget
	{
		protected override void OnTextChanged(EventArgs e) { Invalidate(); base.OnTextChanged(e); }
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			g.Clear(BackColor);
			Theme.Prepare(g);
			RectangleF rect = new RectangleF(0.5f, 0.5f, Width - 2f, Height - 2f);
			float cut = Theme.CutLarge * 1.5f;
			using (GraphicsPath p = Theme.Chamfer(rect, cut))
			{
				if (!Enabled)
				{
					using (SolidBrush b = new SolidBrush(Theme.Raised)) g.FillPath(b, p);
					using (Pen pen = new Pen(Theme.Line, Theme.Sf(1f))) g.DrawPath(pen, p);
				}
				else
				{
					Color top = Pressed ? Theme.AmberDeep : Hover ? Theme.AmberHover : Theme.AmberBright;
					Color bot = Pressed ? Theme.Amber : Hover ? Theme.Amber : Theme.AmberDeep;
					using (LinearGradientBrush b = new LinearGradientBrush(rect, top, bot, LinearGradientMode.Vertical))
						g.FillPath(b, p);
					using (Pen hi = new Pen(Color.FromArgb(95, 255, 245, 210), Theme.Sf(1.2f)))
						g.DrawLine(hi, rect.Left + cut, rect.Top + 1f, rect.Right - 1f, rect.Top + 1f);
				}
			}
			Rectangle textRect = new Rectangle(0, Pressed ? Theme.S(1) : 0, Width, Height);
			Theme.Text(g, Text, Theme.Launch, Enabled ? Theme.Surface : Theme.Muted, textRect,
				TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
		}
	}

	/// Secondary action: outlined, small chamfer.
	class FlatButton : Widget
	{
		public bool Accent;
		protected override void OnTextChanged(EventArgs e) { Invalidate(); base.OnTextChanged(e); }
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			g.Clear(BackColor);
			Theme.Prepare(g);
			using (GraphicsPath p = Theme.Chamfer(new RectangleF(0.5f, 0.5f, Width - 2f, Height - 2f), Theme.CutSmall))
			{
				Color fill = !Enabled ? Theme.Card : Accent ? (Pressed ? Theme.AmberDeep : Hover ? Theme.AmberBright : Theme.Amber) : (Pressed ? Theme.Card : Hover ? Theme.Raised : Theme.Card);
				using (SolidBrush b = new SolidBrush(fill)) g.FillPath(b, p);
				Color border = !Enabled ? Theme.Line : Accent ? Theme.AmberBright : (Hover ? Theme.Amber : Theme.Line);
				using (Pen pen = new Pen(border, Theme.Sf(1f))) g.DrawPath(pen, p);
			}
			Color txt = !Enabled ? Theme.Dim : Accent ? Theme.Surface : Theme.Ink;
			Theme.Text(g, Text, Accent ? Theme.BodyBold : Theme.Body, txt, ClientRectangle,
				TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
		}
	}

	/// Chamfered progress bar for GitHub update downloads.
	class ChamferProgressBar : Control
	{
		int percent;
		public int Percent { get { return percent; } set { percent = Math.Max(0, Math.Min(100, value)); Invalidate(); } }
		public ChamferProgressBar()
		{
			SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
			BackColor = Theme.Surface;
		}
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			g.Clear(BackColor);
			Theme.Prepare(g);
			RectangleF r = new RectangleF(0.5f, 0.5f, Width - 2f, Height - 2f);
			float cut = Math.Min(Theme.CutSmall, Height / 2f);
			using (GraphicsPath p = Theme.Chamfer(r, cut))
			{
				using (SolidBrush b = new SolidBrush(Theme.Card)) g.FillPath(b, p);
				if (percent > 0)
				{
					Region prev = g.Clip;
					g.SetClip(p);
					float fillW = (Width - 1f) * percent / 100f;
					using (SolidBrush fb = new SolidBrush(Theme.Amber))
						g.FillRectangle(fb, 0.5f, 0.5f, fillW, Height - 1f);
					g.Clip = prev;
				}
				using (Pen pen = new Pen(Theme.Line, Theme.Sf(1f))) g.DrawPath(pen, p);
			}
		}
	}

	/// Window glyph button (minimise / close) in the title strip.
	class GlyphButton : Widget
	{
		public bool IsClose;
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			g.Clear(Hover ? (IsClose ? Theme.Danger : Theme.Raised) : Theme.Surface);
			Theme.Prepare(g);
			using (Pen pen = new Pen(Hover ? Theme.Ink : Theme.Muted, Theme.Sf(1.4f)))
			{
				float cx = Width / 2f, cy = Height / 2f, d = Theme.Sf(4.8f);
				if (IsClose) { g.DrawLine(pen, cx - d, cy - d, cx + d, cy + d); g.DrawLine(pen, cx + d, cy - d, cx - d, cy + d); }
				else g.DrawLine(pen, cx - d - Theme.Sf(1f), cy, cx + d + Theme.Sf(1f), cy);
			}
		}
	}

	/// Check box: square with a small chamfer, amber when on.
	class CheckRow : Widget
	{
		bool on;
		public event EventHandler Changed;
		public bool Checked { get { return on; } set { on = value; Invalidate(); } }
		protected override void OnClick(EventArgs e)
		{
			on = !on; Invalidate();
			if (Changed != null) Changed(this, EventArgs.Empty);
			base.OnClick(e);
		}
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			g.Clear(BackColor);
			Theme.Prepare(g);
			float boxSz = Theme.Sf(18f);
			RectangleF box = new RectangleF(Theme.Sf(1f), (Height - boxSz) / 2f, boxSz, boxSz);
			using (GraphicsPath p = Theme.Chamfer(box, Theme.Sf(3f)))
			{
				if (on)
				{
					using (SolidBrush b = new SolidBrush(Hover ? Theme.AmberBright : Theme.Amber)) g.FillPath(b, p);
				}
				else
				{
					using (SolidBrush b = new SolidBrush(Hover ? Theme.Raised : Theme.Card)) g.FillPath(b, p);
					using (Pen pen = new Pen(Hover ? Theme.Amber : Theme.LineStrong, Theme.Sf(1.2f))) g.DrawPath(pen, p);
				}
			}
			if (on)
				using (Pen pen = new Pen(Theme.Surface, Theme.Sf(2.1f)))
					g.DrawLines(pen, new PointF[] {
						new PointF(box.X + boxSz * 0.24f, box.Y + boxSz * 0.52f),
						new PointF(box.X + boxSz * 0.43f, box.Y + boxSz * 0.71f),
						new PointF(box.X + boxSz * 0.77f, box.Y + boxSz * 0.30f) });
			int textX = Theme.S(28);
			Theme.Text(g, Text, Theme.Body, Hover ? Theme.Ink : Theme.Ink, new Rectangle(textX, 0, Width - textX, Height), TextFormatFlags.VerticalCenter);
		}
	}

	/// One choice out of a few: chamfered cells, the chosen one raised with an amber bar on its left edge.
	class Segmented : Widget
	{
		string[] options = new string[0];
		int selected;
		int hoverIndex = -1;
		int fitWidth;
		public event EventHandler Changed;
		public int FitWidth { get { return fitWidth; } set { fitWidth = value; if (options.Length > 0) Relayout(); } }
		public string[] Options { get { return options; } set { options = value; Relayout(); } }
		public int Selected { get { return selected; } set { selected = value; Invalidate(); } }
		readonly List<Rectangle> cells = new List<Rectangle>();

		void Relayout()
		{
			cells.Clear();
			int h = Theme.S(32);
			int pad = Theme.S(26);
			int gap = Theme.S(6);
			if (fitWidth > 0 && options.Length > 0)
			{
				int[] baseW = new int[options.Length];
				int minPad = Theme.S(14);
				int sum = 0;
				for (int i = 0; i < options.Length; ++i)
				{
					baseW[i] = TextRenderer.MeasureText(options[i], Theme.Body).Width + minPad;
					sum += baseW[i];
				}
				int avail = fitWidth - gap * (options.Length - 1);
				int extra = avail - sum;
				int x = 0;
				for (int i = 0; i < options.Length; ++i)
				{
					int w;
					if (i == options.Length - 1)
						w = Math.Max(Theme.S(40), fitWidth - x);
					else if (extra >= 0)
						w = baseW[i] + extra / options.Length;
					else
						w = Math.Max(Theme.S(40), (int)Math.Round((double)baseW[i] * avail / Math.Max(1, sum)));
					cells.Add(new Rectangle(x, 0, w, h));
					x += w + gap;
				}
				Size = new Size(fitWidth, h);
				Invalidate();
				return;
			}
			int cx = 0;
			foreach (string o in options)
			{
				int w = Math.Max(Theme.S(62), TextRenderer.MeasureText(o, Theme.Body).Width + pad);
				cells.Add(new Rectangle(cx, 0, w, h));
				cx += w + gap;
			}
			Size = new Size(Math.Max(1, cx - gap), h);
			Invalidate();
		}

		int HitTest(Point p)
		{
			for (int i = 0; i < cells.Count; ++i) if (cells[i].Contains(p)) return i;
			return -1;
		}
		protected override void OnMouseMove(MouseEventArgs e) { int h = HitTest(e.Location); if (h != hoverIndex) { hoverIndex = h; Invalidate(); } base.OnMouseMove(e); }
		protected override void OnMouseLeave(EventArgs e) { hoverIndex = -1; base.OnMouseLeave(e); }
		protected override void OnMouseClick(MouseEventArgs e)
		{
			int h = HitTest(e.Location);
			if (h >= 0 && h != selected && Enabled)
			{
				selected = h; Invalidate();
				if (Changed != null) Changed(this, EventArgs.Empty);
			}
			base.OnMouseClick(e);
		}
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			g.Clear(BackColor);
			Theme.Prepare(g);
			for (int i = 0; i < cells.Count; ++i)
			{
				Rectangle c = cells[i];
				bool sel = i == selected;
				bool hov = i == hoverIndex && Enabled;
				using (GraphicsPath p = Theme.Chamfer(new RectangleF(c.X + 0.5f, c.Y + 0.5f, c.Width - 1.5f, c.Height - 1.5f), Theme.CutSmall))
				{
					if (sel) using (SolidBrush b = new SolidBrush(Theme.Raised)) g.FillPath(b, p);
					else if (hov) using (SolidBrush b = new SolidBrush(Theme.RowHover)) g.FillPath(b, p);
					else using (SolidBrush b = new SolidBrush(Theme.Card)) g.FillPath(b, p);
					Color border = sel ? Theme.LineStrong : hov ? Theme.Muted : Theme.Line;
					using (Pen pen = new Pen(border, Theme.Sf(1f))) g.DrawPath(pen, p);
				}
				if (sel)
				{
					int barW = Math.Max(2, Theme.S(3));
					int barY = (int)Math.Ceiling(Theme.CutSmall + Theme.Sf(1.5f));
					using (SolidBrush b = new SolidBrush(Enabled ? Theme.Amber : Theme.Dim))
						g.FillRectangle(b, c.X + 1, c.Y + barY, barW, Math.Max(4, c.Height - barY * 2));
				}
				Color textColor = !Enabled ? Theme.Dim : sel ? Theme.Ink : hov ? Theme.Ink : Theme.Muted;
				Theme.Text(g, options[i], Theme.Body, textColor, c,
					TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
			}
		}
	}

	/// A value stepped through a list: ‹ value ›. Supports click and mouse wheel.
	class Stepper : Widget
	{
		public string[] Values = new string[0];
		int index;
		int hoverSide;
		public event EventHandler Changed;
		public int Index { get { return index; } set { index = Math.Max(0, Math.Min(value, Math.Max(0, Values.Length - 1))); Invalidate(); } }
		public string Value { get { return Values.Length == 0 ? "" : Values[index]; } }
		public Stepper() { Size = new Size(Theme.S(212), Theme.S(32)); }

		int SideWidth { get { return Theme.S(34); } }

		void StepBy(int delta)
		{
			if (!Enabled || Values.Length == 0) return;
			int next = Math.Max(0, Math.Min(index + delta, Values.Length - 1));
			if (next != index)
			{
				index = next; Invalidate();
				if (Changed != null) Changed(this, EventArgs.Empty);
			}
		}

		protected override void OnMouseMove(MouseEventArgs e)
		{
			int sw = SideWidth;
			int s = e.X < sw ? -1 : e.X > Width - sw ? 1 : 0;
			if (s != hoverSide) { hoverSide = s; Invalidate(); }
			base.OnMouseMove(e);
		}
		protected override void OnMouseLeave(EventArgs e) { hoverSide = 0; base.OnMouseLeave(e); }
		protected override void OnMouseClick(MouseEventArgs e)
		{
			int sw = SideWidth;
			int step = e.X < sw ? -1 : e.X > Width - sw ? 1 : 0;
			if (step != 0) StepBy(step);
			base.OnMouseClick(e);
		}
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			g.Clear(BackColor);
			Theme.Prepare(g);
			int sw = SideWidth;
			using (GraphicsPath p = Theme.Chamfer(new RectangleF(0.5f, 0.5f, Width - 2f, Height - 2f), Theme.CutSmall))
			{
				using (SolidBrush b = new SolidBrush(Theme.Card)) g.FillPath(b, p);
				using (Pen pen = new Pen(Hover && Enabled ? Theme.LineStrong : Theme.Line, Theme.Sf(1f))) g.DrawPath(pen, p);
			}
			Rectangle left = new Rectangle(0, 0, sw, Height), right = new Rectangle(Width - sw, 0, sw, Height);
			using (Pen pen = new Pen(Theme.Line, Theme.Sf(1f)))
			{
				int pad = Theme.S(6);
				g.DrawLine(pen, sw, pad, sw, Height - pad - 1);
				g.DrawLine(pen, Width - sw - 1, pad, Width - sw - 1, Height - pad - 1);
			}
			bool canLeft = Enabled && index > 0, canRight = Enabled && index < Values.Length - 1;
			Theme.Text(g, "‹", Theme.Section, canLeft ? (hoverSide < 0 ? Theme.AmberBright : Theme.Ink) : Theme.Line, left, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
			Theme.Text(g, "›", Theme.Section, canRight ? (hoverSide > 0 ? Theme.AmberBright : Theme.Ink) : Theme.Line, right, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
			Theme.Text(g, Value, Theme.Mono, Enabled ? Theme.Ink : Theme.Dim, new Rectangle(sw, 0, Width - sw * 2, Height),
				TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
		}
	}

	/// Tabs: clean header strip with hover feedback and bold active amber underline.
	class TabStrip : Widget
	{
		public string[] Tabs = new string[0];
		int selected;
		int hoverIndex = -1;
		public event EventHandler Changed;
		public int Selected { get { return selected; } set { selected = value; Invalidate(); } }
		readonly List<Rectangle> cells = new List<Rectangle>();
		void Layout2()
		{
			cells.Clear();
			int x = 0;
			int pad = Theme.S(10), gap = Theme.S(24);
			foreach (string t in Tabs)
			{
				int w = TextRenderer.MeasureText(t, Theme.TabActive).Width + pad;
				cells.Add(new Rectangle(x, 0, w, Height));
				x += w + gap;
			}
		}
		protected override void OnMouseMove(MouseEventArgs e)
		{
			Layout2();
			int h = -1;
			for (int i = 0; i < cells.Count; ++i) if (cells[i].Contains(e.Location)) { h = i; break; }
			if (h != hoverIndex) { hoverIndex = h; Invalidate(); }
			base.OnMouseMove(e);
		}
		protected override void OnMouseLeave(EventArgs e) { hoverIndex = -1; base.OnMouseLeave(e); }
		protected override void OnMouseClick(MouseEventArgs e)
		{
			Layout2();
			for (int i = 0; i < cells.Count; ++i)
				if (cells[i].Contains(e.Location) && i != selected)
				{
					selected = i; Invalidate();
					if (Changed != null) Changed(this, EventArgs.Empty);
				}
			base.OnMouseClick(e);
		}
		protected override void OnPaint(PaintEventArgs e)
		{
			Layout2();
			Graphics g = e.Graphics;
			g.Clear(BackColor);
			using (Pen pen = new Pen(Theme.Line, Theme.Sf(1f))) g.DrawLine(pen, 0, Height - 1, Width, Height - 1);
			int barH = Math.Max(2, Theme.S(3));
			for (int i = 0; i < cells.Count; ++i)
			{
				bool sel = i == selected;
				bool hov = i == hoverIndex;
				Color c = sel ? Theme.Ink : hov ? Theme.Ink : Theme.Muted;
				Theme.Text(g, Tabs[i], sel ? Theme.TabActive : Theme.Tab, c,
					new Rectangle(cells[i].X, 0, cells[i].Width, Height - barH - Theme.S(4)),
					TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
				if (sel) using (SolidBrush b = new SolidBrush(Theme.Amber)) g.FillRectangle(b, cells[i].X, Height - barH, cells[i].Width, barH);
				else if (hov) using (SolidBrush b = new SolidBrush(Theme.LineStrong)) g.FillRectangle(b, cells[i].X, Height - barH + 1, cells[i].Width, Math.Max(1, barH - 1));
			}
		}
	}

	/// Plain text label with no system background.
	class Label2 : Control
	{
		public Font TextFont = Theme.Body;
		public Color Color = Theme.Ink;
		public TextFormatFlags Flags = TextFormatFlags.Left | TextFormatFlags.Top | TextFormatFlags.WordBreak;
		public Label2()
		{
			SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
		}
		protected override void OnTextChanged(EventArgs e) { Invalidate(); base.OnTextChanged(e); }
		protected override void OnPaint(PaintEventArgs e)
		{
			e.Graphics.Clear(BackColor);
			Theme.Text(e.Graphics, Text, TextFont, Color, ClientRectangle, Flags);
		}
	}

	/// Section divider header inside a settings page or left column.
	class SectionHeader : Control
	{
		public SectionHeader(string title, Color back)
		{
			SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
			Text = title;
			BackColor = back;
		}
		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			g.Clear(BackColor);
			int textW = TextRenderer.MeasureText(Text, Theme.Group).Width;
			Theme.Text(g, Text, Theme.Group, Theme.Amber, new Rectangle(0, 0, textW + Theme.S(4), Height), TextFormatFlags.Left | TextFormatFlags.VerticalCenter);
			int lineX = textW + Theme.S(12);
			if (lineX < Width)
				using (Pen pen = new Pen(Theme.Line, Theme.Sf(1f)))
					g.DrawLine(pen, lineX, Height / 2, Width, Height / 2);
		}
	}

	/// A single structured row (title + optional hint on left, interactive control on right, hairline divider below).
	class SettingRow : Control
	{
		readonly string title;
		readonly string hint;
		readonly Control control;
		readonly int labelW;
		readonly int hintH;
		public bool DrawDivider = true;

		public SettingRow(string title, string hint, Control control, int width)
		{
			SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
			this.title = title;
			this.hint = hint;
			this.control = control;
			BackColor = Theme.Panel;

			int padX = Theme.S(10);
			int padY = Theme.S(10);
			int ctrlRight = width - padX;
			int ctrlX = ctrlRight - control.Width;
			labelW = Math.Max(Theme.S(80), ctrlX - padX - Theme.S(14));
			int titleH = TextRenderer.MeasureText(title, Theme.Body).Height;
			hintH = hint == null ? 0 : TextRenderer.MeasureText(hint, Theme.Small, new Size(labelW, Theme.S(120)), TextFormatFlags.WordBreak).Height;
			int textBlockH = titleH + (hint == null ? 0 : Theme.S(2) + hintH);
			int rowH = Math.Max(control.Height, textBlockH) + padY * 2;

			Size = new Size(width, rowH);
			control.Location = new Point(ctrlX, (rowH - control.Height) / 2);
			control.BackColor = Theme.Panel;
			Controls.Add(control);
		}

		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			g.Clear(BackColor);
			int padX = Theme.S(10);
			int titleH = TextRenderer.MeasureText(title, Theme.Body).Height;
			int textBlockH = titleH + (hint == null ? 0 : Theme.S(2) + hintH);
			int topY = (Height - textBlockH) / 2;
			Theme.Text(g, title, Theme.Body, control.Enabled ? Theme.Ink : Theme.Muted,
				new Rectangle(padX, topY, labelW, titleH + Theme.S(2)), TextFormatFlags.Left | TextFormatFlags.Top);
			if (hint != null)
				Theme.Text(g, hint, Theme.Small, Theme.Muted,
					new Rectangle(padX, topY + titleH + Theme.S(2), labelW, hintH + Theme.S(2)),
					TextFormatFlags.Left | TextFormatFlags.Top | TextFormatFlags.WordBreak);
			if (DrawDivider)
				using (Pen pen = new Pen(Theme.LineSoft, Theme.Sf(1f)))
					g.DrawLine(pen, padX, Height - 1, Width - padX, Height - 1);
		}
	}

	/// Recessed tactical status card on the left sidebar.
	class StatusCard : Control
	{
		public string Headline = "";
		public string Detail = "";
		public string DxLine = "";
		public Color Accent = Theme.Amber;
		public Color DxColor = Theme.Muted;

		public StatusCard()
		{
			SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
			BackColor = Theme.Surface;
		}

		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			g.Clear(BackColor);
			Theme.Prepare(g);
			RectangleF rect = new RectangleF(0.5f, 0.5f, Width - 2f, Height - 2f);
			using (GraphicsPath p = Theme.Chamfer(rect, Theme.CutSmall * 1.5f))
			{
				using (SolidBrush b = new SolidBrush(Theme.Card)) g.FillPath(b, p);
				using (Pen pen = new Pen(Theme.Line, Theme.Sf(1f))) g.DrawPath(pen, p);
			}
			// Left vertical accent bar
			int barW = Math.Max(3, Theme.S(3));
			int barTop = Theme.S(8);
			using (SolidBrush b = new SolidBrush(Accent))
				g.FillRectangle(b, 1, barTop, barW, Height - barTop * 2);

			// Status dot + headline
			int padL = Theme.S(16);
			int padT = Theme.S(11);
			int dot = Theme.S(8);
			int headH = Theme.S(20);
			using (SolidBrush b = new SolidBrush(Accent))
				g.FillEllipse(b, padL, padT + (headH - dot) / 2f, dot, dot);

			Theme.Text(g, Headline, Theme.BodyBold, Theme.Ink,
				new Rectangle(padL + dot + Theme.S(8), padT, Width - padL - dot - Theme.S(18), headH),
				TextFormatFlags.Left | TextFormatFlags.VerticalCenter | TextFormatFlags.EndEllipsis);

			int y2 = padT + headH + Theme.S(5);
			Theme.Text(g, Detail, Theme.Small, Theme.Muted,
				new Rectangle(padL, y2, Width - padL - Theme.S(12), Theme.S(18)),
				TextFormatFlags.Left | TextFormatFlags.Top | TextFormatFlags.EndEllipsis);

			if (!string.IsNullOrEmpty(DxLine))
			{
				int y3 = y2 + Theme.S(18);
				Theme.Text(g, DxLine, Theme.Small, DxColor,
					new Rectangle(padL, y3, Width - padL - Theme.S(12), Theme.S(28)),
					TextFormatFlags.Left | TextFormatFlags.Top | TextFormatFlags.WordBreak);
			}
		}
	}

	/// Custom-scrolled container for tab pages: smooth mouse wheel + slim amber scrollbar (no system grey bars).
	class ScrollPage : Control
	{
		readonly Panel inner = new Panel();
		int scrollY;
		int contentHeight;
		bool draggingThumb;
		int dragOffsetY;

		public ScrollPage()
		{
			SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
			BackColor = Theme.Panel;
			inner.BackColor = Theme.Panel;
			inner.Location = new Point(0, 0);
			Controls.Add(inner);
		}

		public int ContentWidth { get { return Width - Theme.S(14); } }
		public Control Inner { get { return inner; } }

		public void SetContentHeight(int h)
		{
			contentHeight = h;
			inner.Size = new Size(ContentWidth, Math.Max(Height, h));
			SetScroll(scrollY);
		}

		public int MaxScroll { get { return Math.Max(0, contentHeight - Height); } }

		public void SetScroll(int y)
		{
			int clamped = Math.Max(0, Math.Min(y, MaxScroll));
			scrollY = clamped;
			inner.Top = -scrollY;
			Invalidate();
		}

		public void ScrollDelta(int deltaWheel)
		{
			if (MaxScroll <= 0) return;
			int step = Theme.S(48);
			SetScroll(scrollY - Math.Sign(deltaWheel) * step);
		}

		Rectangle ThumbRect()
		{
			if (MaxScroll <= 0) return Rectangle.Empty;
			int barW = Math.Max(4, Theme.S(5));
			int trackX = Width - barW - Theme.S(2);
			int trackTop = Theme.S(4);
			int trackH = Height - Theme.S(8);
			int thumbH = Math.Max(Theme.S(28), (int)((long)trackH * Height / contentHeight));
			int thumbY = trackTop + (int)((long)(trackH - thumbH) * scrollY / MaxScroll);
			return new Rectangle(trackX, thumbY, barW, thumbH);
		}

		protected override void OnMouseDown(MouseEventArgs e)
		{
			Rectangle tr = ThumbRect();
			if (!tr.IsEmpty && e.X >= tr.X - Theme.S(6))
			{
				if (tr.Contains(e.Location))
				{
					draggingThumb = true;
					dragOffsetY = e.Y - tr.Y;
				}
				else
				{
					int trackTop = Theme.S(4);
					int trackH = Math.Max(1, Height - Theme.S(8) - tr.Height);
					float frac = Math.Max(0f, Math.Min(1f, (float)(e.Y - trackTop - tr.Height / 2) / trackH));
					SetScroll((int)(frac * MaxScroll));
				}
			}
			base.OnMouseDown(e);
		}

		protected override void OnMouseMove(MouseEventArgs e)
		{
			if (draggingThumb && MaxScroll > 0)
			{
				Rectangle tr = ThumbRect();
				int trackTop = Theme.S(4);
				int trackH = Math.Max(1, Height - Theme.S(8) - tr.Height);
				float frac = Math.Max(0f, Math.Min(1f, (float)(e.Y - dragOffsetY - trackTop) / trackH));
				SetScroll((int)(frac * MaxScroll));
			}
			base.OnMouseMove(e);
		}

		protected override void OnMouseUp(MouseEventArgs e)
		{
			draggingThumb = false;
			base.OnMouseUp(e);
		}

		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			g.Clear(BackColor);
			Rectangle tr = ThumbRect();
			if (!tr.IsEmpty)
			{
				using (SolidBrush track = new SolidBrush(Theme.Card))
					g.FillRectangle(track, tr.X, Theme.S(4), tr.Width, Height - Theme.S(8));
				using (SolidBrush thumb = new SolidBrush(draggingThumb ? Theme.AmberBright : Theme.Amber))
					g.FillRectangle(thumb, tr);
			}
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

		public Game(string dir)
		{
			Dir = dir;
			string docs = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
			DataDir = System.IO.Path.Combine(docs, "Command and Conquer Generals Zero Hour Data");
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

		public string BuildId()
		{
			try
			{
				using (FileStream fs = File.OpenRead(F("generals.ctr")))
				using (BinaryReader br = new BinaryReader(fs))
				{
					fs.Position = 0x3C; int pe = br.ReadInt32();
					fs.Position = pe + 8;
					uint stamp = br.ReadUInt32();
					DateTime built = new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc).AddSeconds(stamp).ToLocalTime();
					return stamp.ToString("X8") + " від " + built.ToString("d MMMM, HH:mm", new System.Globalization.CultureInfo("uk-UA"));
				}
			}
			catch (Exception) { return "невідома (немає generals.ctr)"; }
		}

		public bool Flag(string name) { return File.Exists(F("Contra_S\\" + name + ".on")); }
		public void SetFlag(string name, bool on)
		{
			string onPath = F("Contra_S\\" + name + ".on"), offPath = F("Contra_S\\" + name + ".off");
			if (on && !File.Exists(onPath)) { if (File.Exists(offPath)) File.Move(offPath, onPath); else File.WriteAllText(onPath, ""); }
			if (!on && File.Exists(onPath)) { if (File.Exists(offPath)) File.Delete(offPath); File.Move(onPath, offPath); }
		}

		public string LastDX11(out bool isOk)
		{
			isOk = false;
			try
			{
				string path = F("Contra_S\\status.txt");
				if (!File.Exists(path)) return null;
				foreach (string line in File.ReadAllLines(path))
					if (line.StartsWith("DX11:"))
					{
						if (line.Contains(": ON")) { isOk = true; return "У минулому запуску DX11 працював."; }
						if (line.Contains("no D3D11 device"))
						{
							Match m = Regex.Match(line, "HRESULT ([0-9A-F]{8})");
							return "У минулому запуску DX11 не створився" + (m.Success ? " (" + m.Groups[1].Value + ")" : "") + ", гра йшла на D3D8.";
						}
						return null;
					}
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
	// Main window.
	// ------------------------------------------------------------------------------------------------
	class MainForm : Form
	{
		readonly Game game;
		readonly Settings settings;
		readonly OptionsIni options;
		readonly Bitmap emblem;
		readonly LaunchButton launch = new LaunchButton();
		readonly StatusCard statusCard = new StatusCard();
		readonly Label2 updates = new Label2();
		readonly FlatButton updateBtn = new FlatButton();
		readonly ChamferProgressBar updateBar = new ChamferProgressBar();
		readonly TabStrip tabs = new TabStrip();
		readonly ScrollPage[] pages = { new ScrollPage(), new ScrollPage(), new ScrollPage() };
		readonly System.Windows.Forms.Timer watch = new System.Windows.Forms.Timer();
		bool gameStarted;
		bool updateBusy;
		ReleaseInfo latestRelease;

		const int BaseW = 1040, BaseH = 656;
		const int BaseRightX = 424, BaseTopY = 42;

		[DllImport("user32.dll")] static extern bool ReleaseCapture();
		[DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h, int msg, IntPtr w, IntPtr l);
		[DllImport("user32.dll")] static extern uint GetDpiForSystem();

		static float DetectScale(float? overrideScale)
		{
			float s = 1.0f;
			if (overrideScale.HasValue)
			{
				s = overrideScale.Value;
			}
			else
			{
				try
				{
					uint dpi = GetDpiForSystem();
					if (dpi >= 72 && dpi <= 384) s = dpi / 96f;
				}
				catch (Exception)
				{
					using (Graphics g = Graphics.FromHwnd(IntPtr.Zero))
						s = g.DpiX / 96f;
				}
			}
			Rectangle wa = Screen.PrimaryScreen.WorkingArea;
			float maxW = (wa.Width * 0.94f) / BaseW;
			float maxH = (wa.Height * 0.94f) / BaseH;
			return Math.Max(0.75f, Math.Min(s, Math.Min(maxW, maxH)));
		}

		public MainForm(Game game, bool park, float? overrideScale)
		{
			this.game = game;
			Theme.InitScale(DetectScale(overrideScale));
			emblem = Theme.LoadEmblem();

			settings = new Settings(game.F("Contra_S\\Launcher\\launcher.ini"));
			if (park) game.ParkVanillaOptions();
			options = new OptionsIni(!park && File.Exists(game.D("Options_CTR.ini")) && !File.Exists(game.F("Contra_S\\Launcher\\options_swapped.flag"))
				? game.D("Options_CTR.ini") : game.D("Options.ini"));

			Text = "Generals SX";
			FormBorderStyle = FormBorderStyle.None;
			StartPosition = FormStartPosition.CenterScreen;
			AutoScaleMode = AutoScaleMode.None;
			ClientSize = new Size(Theme.S(BaseW), Theme.S(BaseH));
			BackColor = Theme.Surface;
			DoubleBuffered = true;
			try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch (Exception) { }

			int btnW = Theme.S(46), btnH = Theme.S(34);
			GlyphButton close = new GlyphButton { IsClose = true, Bounds = new Rectangle(ClientSize.Width - btnW - 1, 1, btnW, btnH) };
			close.Click += delegate { Close(); };
			GlyphButton min = new GlyphButton { Bounds = new Rectangle(ClientSize.Width - btnW * 2 - 1, 1, btnW, btnH) };
			min.Click += delegate { WindowState = FormWindowState.Minimized; };
			Controls.Add(close); Controls.Add(min);

			BuildLeft();
			BuildRight();
			RefreshState();

			watch.Interval = 1500;
			watch.Tick += delegate { RefreshState(); };
			watch.Start();

			if (park) CheckForUpdates();
		}

		protected override void OnMouseWheel(MouseEventArgs e)
		{
			if (tabs.Selected >= 0 && tabs.Selected < pages.Length)
				pages[tabs.Selected].ScrollDelta(e.Delta);
			base.OnMouseWheel(e);
		}

		Label2 AddLabel(string text, Font font, Color color, Rectangle bounds, Color back)
		{
			Label2 l = new Label2 { Text = text, TextFont = font, Color = color, Bounds = bounds, BackColor = back };
			Controls.Add(l);
			return l;
		}

		void BuildLeft()
		{
			int lx = Theme.S(32);
			int lw = Theme.S(360);

			// Brand header (emblem painted in OnPaint at lx, 44)
			int textX = emblem != null ? lx + Theme.S(68) : lx;
			int textW = lw - (textX - lx);
			AddLabel("Generals SX", Theme.Title, Theme.Ink, new Rectangle(textX, Theme.S(46), textW, Theme.S(36)), Theme.Surface);
			AddLabel("Contra X Beta 2 · TheSuperHackers · v" + game.ModVersion(), Theme.Small, Theme.Muted, new Rectangle(textX + Theme.S(1), Theme.S(84), textW, Theme.S(18)), Theme.Surface);

			// Primary Launch CTA
			launch.Text = "ЗАПУСТИТИ ГРУ";
			launch.Bounds = new Rectangle(lx, Theme.S(132), lw, Theme.S(70));
			launch.BackColor = Theme.Surface;
			launch.Click += delegate { StartGame(); };
			Controls.Add(launch);

			// Recessed Status Card
			statusCard.Bounds = new Rectangle(lx, Theme.S(218), lw, Theme.S(96));
			Controls.Add(statusCard);

			// Section: Launch options
			SectionHeader launchHdr = new SectionHeader("ЗАПУСК", Theme.Surface);
			launchHdr.Bounds = new Rectangle(lx, Theme.S(334), lw, Theme.S(20));
			Controls.Add(launchHdr);

			int dispMode = settings.Get("Borderless") ? 1 : settings.Get("Windowed") ? 2 : 0;
			Segmented displayMode = new Segmented
			{
				FitWidth = lw,
				Options = new[] { "Повний екран", "Без рамки", "У вікні" },
				Selected = dispMode,
				BackColor = Theme.Surface,
				Location = new Point(lx, Theme.S(360))
			};
			displayMode.Changed += delegate
			{
				settings.Set("Borderless", displayMode.Selected == 1);
				settings.Set("Windowed", displayMode.Selected == 2);
				settings.Save();
			};
			CheckRow quick = new CheckRow { Text = "Без вступних роликів", Checked = settings.Get("Quickstart"), Bounds = new Rectangle(lx, Theme.S(400), lw, Theme.S(28)), BackColor = Theme.Surface };
			quick.Changed += delegate { settings.Set("Quickstart", quick.Checked); settings.Save(); };
			Controls.Add(displayMode); Controls.Add(quick);

			// Section: Tools (2x2 clean grid)
			SectionHeader toolsHdr = new SectionHeader("ІНСТРУМЕНТИ", Theme.Surface);
			toolsHdr.Bounds = new Rectangle(lx, Theme.S(444), lw, Theme.S(20));
			Controls.Add(toolsHdr);

			int gap = Theme.S(10);
			int bw = (lw - gap) / 2;
			int bh = Theme.S(36);
			int row1Y = Theme.S(474);
			int row2Y = row1Y + bh + gap;

			FlatButton folder = new FlatButton { Text = "Папка гри", Bounds = new Rectangle(lx, row1Y, bw, bh), BackColor = Theme.Surface };
			folder.Click += delegate { Open(game.Dir); };
			FlatButton data = new FlatButton { Text = "Збереження", Bounds = new Rectangle(lx + bw + gap, row1Y, bw, bh), BackColor = Theme.Surface };
			data.Click += delegate { Open(game.DataDir); };
			FlatButton wb = new FlatButton { Text = "WorldBuilder", Bounds = new Rectangle(lx, row2Y, bw, bh), BackColor = Theme.Surface };
			wb.Click += delegate { StartWorldBuilder(); };
			FlatButton prof = new FlatButton { Text = "Звіт після гри", Bounds = new Rectangle(lx + bw + gap, row2Y, bw, bh), BackColor = Theme.Surface };
			prof.Click += delegate { OpenProfilerReport(); };
			Controls.Add(folder); Controls.Add(data); Controls.Add(wb); Controls.Add(prof);

			int updY = Theme.S(582);
			int updBtnW = Theme.S(116);
			int updBtnH = Theme.S(30);
			updates.Bounds = new Rectangle(lx, updY + Theme.S(5), lw - updBtnW - Theme.S(10), Theme.S(20));
			updates.BackColor = Theme.Surface;
			updates.TextFont = Theme.Small;
			updates.Color = Theme.Muted;
			updates.Text = "v" + game.ModVersion() + " · Остання версія";
			Controls.Add(updates);

			updateBar.Bounds = new Rectangle(lx, updY + Theme.S(24), lw - updBtnW - Theme.S(10), Theme.S(10));
			updateBar.Visible = false;
			Controls.Add(updateBar);

			updateBtn.Text = "Перевірити";
			updateBtn.Bounds = new Rectangle(lx + lw - updBtnW, updY, updBtnW, updBtnH);
			updateBtn.BackColor = Theme.Surface;
			updateBtn.Click += delegate { OnUpdateButtonClick(); };
			Controls.Add(updateBtn);
		}

		void OnUpdateButtonClick()
		{
			if (updateBusy) return;
			if (latestRelease != null && latestRelease.Version > GitHubUpdater.ParseVersion(game.ModVersion()))
			{
				if (Game.Running("generals")) { Note("Закрийте гру перед оновленням.", true); return; }
				StartUpdate(latestRelease);
			}
			else
			{
				CheckForUpdates();
			}
		}

		void CheckForUpdates()
		{
			if (updateBusy) return;
			updateBusy = true;
			updates.Color = Theme.Muted;
			updates.Text = "v" + game.ModVersion() + " · Перевірка оновлень...";
			updateBtn.Enabled = false;
			updateBtn.Accent = false;
			updateBtn.Text = "Перевірка";
			updateBar.Visible = false;

			Thread t = new Thread(delegate ()
			{
				ReleaseInfo rel = null;
				string err = null;
				try { rel = GitHubUpdater.CheckLatest(); }
				catch (WebException ex)
				{
					HttpWebResponse r = ex.Response as HttpWebResponse;
					if (r != null && (int)r.StatusCode == 404) err = "Релізів ще немає";
					else err = "Немає зв'язку з GitHub";
				}
				catch (Exception) { err = "Помилка перевірки оновлень"; }

				try
				{
					if (!IsDisposed && IsHandleCreated)
						BeginInvoke((Action)delegate ()
						{
							updateBusy = false;
							updateBtn.Enabled = true;
							string curStr = game.ModVersion();
							if (err != null)
							{
								latestRelease = null;
								updates.Color = Theme.Danger;
								updates.Text = "v" + curStr + " · " + err;
								updateBtn.Accent = false;
								updateBtn.Text = "Повторити";
								return;
							}
							latestRelease = rel;
							Version cur = GitHubUpdater.ParseVersion(curStr);
							if (rel.Version > cur)
							{
								string sizeStr = rel.AssetSize > 0 ? string.Format(" ({0:0.0} МБ)", rel.AssetSize / 1048576.0) : "";
								updates.Color = Theme.AmberBright;
								updates.Text = "Є оновлення v" + rel.VersionText + sizeStr;
								updateBtn.Accent = true;
								updateBtn.Text = "Оновити";
							}
							else
							{
								updates.Color = Theme.Success;
								updates.Text = "v" + curStr + " · Остання версія";
								updateBtn.Accent = false;
								updateBtn.Text = "Перевірити";
							}
						});
				}
				catch (Exception) { }
			});
			t.IsBackground = true;
			t.Start();
		}

		void StartUpdate(ReleaseInfo rel)
		{
			updateBusy = true;
			launch.Enabled = false;
			updateBtn.Enabled = false;
			updateBtn.Accent = false;
			updateBtn.Text = "Оновлення...";
			updates.Top = Theme.S(578);
			updateBar.Percent = 0;
			updateBar.Visible = true;
			updates.Color = Theme.AmberBright;
			updates.Text = "Підготовка до оновлення...";

			Thread t = new Thread(delegate ()
			{
				string msg = "";
				bool ok = false;
				bool restart = false;
				try
				{
					ok = GitHubUpdater.DownloadAndApply(game, rel,
						delegate (int pct, string text)
						{
							try
							{
								if (!IsDisposed && IsHandleCreated)
									BeginInvoke((Action)delegate ()
									{
										updateBar.Percent = pct;
										updates.Text = text;
									});
							}
							catch (Exception) { }
						}, out msg, out restart);
				}
				catch (Exception ex)
				{
					ok = false;
					msg = "Помилка оновлення: " + ex.Message;
				}

				try
				{
					if (!IsDisposed && IsHandleCreated)
						BeginInvoke((Action)delegate ()
						{
							updateBusy = false;
							updateBar.Visible = false;
							updates.Top = Theme.S(587);
							updateBtn.Enabled = true;
							RefreshState();
							if (ok)
							{
								updates.Color = Theme.Success;
								updates.Text = msg;
								updateBtn.Text = "Перевірити";
								if (restart) Close();
								else Note(msg);
							}
							else
							{
								updates.Color = Theme.Danger;
								updates.Text = "Не вдалося оновити";
								updateBtn.Text = "Повторити";
								Note(msg, true);
							}
						});
				}
				catch (Exception) { }
			});
			t.IsBackground = true;
			t.Start();
		}

		void BuildRight()
		{
			int rx = Theme.S(BaseRightX);
			int ty = Theme.S(BaseTopY);
			int panelW = ClientSize.Width - rx - Theme.S(26);
			int panelH = ClientSize.Height - ty - Theme.S(26);
			int padX = Theme.S(22);

			tabs.Tabs = new string[] { "Гра", "Частини Contra", "Графіка" };
			tabs.Bounds = new Rectangle(rx + padX, ty + Theme.S(16), panelW - padX * 2, Theme.S(40));
			tabs.Changed += delegate { ShowPage(tabs.Selected); };
			Controls.Add(tabs);

			Rectangle pageBounds = new Rectangle(rx + padX - Theme.S(10), ty + Theme.S(66), panelW - padX * 2 + Theme.S(20), panelH - Theme.S(82));
			for (int i = 0; i < pages.Length; ++i)
			{
				pages[i].Bounds = pageBounds;
				Controls.Add(pages[i]);
			}

			int y;
			// ================= TAB 0: ГРА =================
			y = Theme.S(6);
			AddGroup(0, ref y, "ІНТЕРФЕЙС ТА КЕРУВАННЯ");
			Choice(0, ref y, "Мова гри", "Українська — переклад Contra_S", new[] { "Українська", "English" },
				settings.Get("LangRU") ? 0 : 1, i => { settings.Set("LangRU", i == 0); settings.Set("LangEN", i == 1); });
			Choice(0, ref y, "Гарячі клавіші", "Розкладка Contra", new[] { "Leikeze", "Оригінальні" },
				settings.Get("LeikezeHotkeys") ? 0 : 1, i => { settings.Set("LeikezeHotkeys", i == 0); settings.Set("LegacyHotkeys", i == 1); });
			Choice(0, ref y, "Фільтр лайки в чаті", null, new[] { "Увімкнено", "Вимкнено" },
				settings.Get("LangF") ? 0 : 1, i => settings.Set("LangF", i == 0), false);

			y += Theme.S(14);
			AddGroup(0, ref y, "АУДІО ТА СТИЛЬ");
			Choice(0, ref y, "Озвучка юнітів", null, new[] { "Англійська", "Рідні мови" },
				settings.Get("VoNew") ? 1 : 0, i => { settings.Set("VoNew", i == 1); settings.Set("VoStandard", i == 0); });
			Choice(0, ref y, "Музика", null, new[] { "Звичайна", "Покращена", "The Score" },
				settings.Get("MusicTheScore") ? 2 : settings.Get("MusicNew") ? 1 : 0,
				i => { settings.Set("MusicStandard", i == 0); settings.Set("MusicNew", i == 1); settings.Set("MusicTheScore", i == 2); });
			Choice(0, ref y, "Портрети генералів", null, new[] { "Звичайні", "Кумедні" },
				settings.Get("GenPicGoo") ? 1 : 0, i => { settings.Set("GenPicGoo", i == 1); settings.Set("GenPicDef", i == 0); }, false);
			pages[0].SetContentHeight(y + Theme.S(8));

			// ================= TAB 1: ЧАСТИНИ CONTRA =================
			y = Theme.S(6);
			AddGroup(1, ref y, "ІНТЕРФЕЙС БОЮ");
			Choice(1, ref y, "Панель керування", null, new[] { "Pro", "Contra", "Стандартна" },
				settings.Get("ControlBarPro") ? 0 : settings.Get("ControlBarStandard") ? 2 : 1,
				i => { settings.Set("ControlBarPro", i == 0); settings.Set("ControlBarContra", i == 1); settings.Set("ControlBarStandard", i == 2); });
			Choice(1, ref y, "Іконки юнітів", null, new[] { "HD", "Стандартні" },
				settings.Get("CameosDouble") ? 0 : 1, i => { settings.Set("CameosDouble", i == 0); settings.Set("CameosStandard", i == 1); }, false);

			y += Theme.S(14);
			AddGroup(1, ref y, "ВІЗУАЛЬНІ ЧАСТИНИ МОДУ");
			Choice(1, ref y, "Туман на картах", null, new[] { "Увімкнено", "Вимкнено" },
				settings.Get("Fog") ? 0 : 1, i => settings.Set("Fog", i == 0));
			Choice(1, ref y, "Ефекти води", null, new[] { "Увімкнено", "Вимкнено" },
				settings.Get("WaterEffects") ? 0 : 1, i => settings.Set("WaterEffects", i == 0));
			Choice(1, ref y, "Дрібні деталі будівель", null, new[] { "Показувати", "Сховати" },
				settings.Get("ExtraBuildingProps") ? 0 : 1, i => settings.Set("ExtraBuildingProps", i == 0), false);
			pages[1].SetContentHeight(y + Theme.S(8));

			// ================= TAB 2: ГРАФІКА =================
			y = Theme.S(6);
			AddGroup(2, ref y, "РУШІЙ ТА ЕКРАН");
			Choice(2, ref y, "Рендер", "DX11 швидший; за помилки гра сама піде на D3D8", new[] { "DX11", "D3D8" },
				game.Flag("DX11") ? 0 : 1, i => game.SetFlag("DX11", i == 0));
			Choice(2, ref y, "Логіка на 2-му ядрі", "Логіка рахується паралельно з рендером кадру", new[] { "Увімкнено", "Вимкнено" },
				game.Flag("LogicParallel") ? 0 : 1, i => game.SetFlag("LogicParallel", i == 0));

			string[] fpsLabels = { "60", "90", "120", "144", "160", "240", "Без ліміту" };
			string[] fpsVals = { "60", "90", "120", "144", "160", "240", "0" };
			string curFps = options.Get("MaxRenderFps") ?? "160";
			int fpsIdx = Array.IndexOf(fpsVals, curFps);
			if (fpsIdx < 0) fpsIdx = 4; // 160
			Step(2, ref y, "Ліміт FPS", "Окремо від швидкості гри в боях", fpsLabels, fpsIdx,
				v => options.Set("MaxRenderFps", fpsVals[Array.IndexOf(fpsLabels, v)]), true);

			string[] modes = DisplayModes();
			string res = (options.Get("Resolution") ?? "").Replace(' ', '×');
			if (res.Length > 0 && Array.IndexOf(modes, res) < 0) modes = modes.Concat(new[] { res }).ToArray();
			Step(2, ref y, "Роздільність", options.Exists ? null : "Options.ini з'явиться після першого запуску гри",
				modes, Array.IndexOf(modes, res), v => options.Set("Resolution", v.Replace('×', ' ')), true);

			string[] heights = Enumerable.Range(0, 25).Select(i => (300 + i * 25).ToString()).ToArray();
			bool camKnown = options.Get("CameraHeightIni") != null || options.Get("CameraHeight") != null;
			Step(2, ref y, "Висота камери", camKnown ? "Синхронізовано з повзунком у налаштуваннях гри" : "З'явиться після першого запуску гри",
				heights, Nearest(heights, options.Get("CameraHeight")), v => options.Set("CameraHeight", v), camKnown);

			string[] gammas = Enumerable.Range(0, 15).Select(i => (30 + i * 5).ToString()).ToArray();
			Step(2, ref y, "Яскравість (Гамма)", null, gammas, Nearest(gammas, options.Get("Gamma") ?? "50"),
				v => options.Set("Gamma", v), true, false);

			y += Theme.S(14);
			AddGroup(2, ref y, "ЯКІСТЬ ЗОБРАЖЕННЯ");

			// 5 quick graphics quality presets right under "ЯКІСТЬ ЗОБРАЖЕННЯ"
			int padPreset = Theme.S(10);
			int presetW = pages[2].ContentWidth - padPreset * 2;
			Segmented presetBar = new Segmented
			{
				FitWidth = presetW,
				Options = new[] { "Дуже низька", "Низька", "Середня", "Висока", "Дуже висока" },
				Selected = -1,
				Enabled = options.Exists,
				BackColor = Theme.Panel,
				Location = new Point(padPreset, y + Theme.S(4))
			};
			pages[2].Inner.Controls.Add(presetBar);
			y += presetBar.Height + Theme.S(14);

			string[] particles = Enumerable.Range(0, 9).Select(i => (1000 + i * 500).ToString()).ToArray();
			Segmented ctrlTex = null, ctrlShadow = null, ctrlAA = null, ctrlFilter = null, ctrlHeat = null, ctrlAnim = null, ctrlCloud = null, ctrlOcc = null;
			Stepper ctrlParticles = null;

			// { TextureReduction, ShadowIdx, Particles, AAIdx, FilterIdx, AnisoLevel, Heat, ExtraAnim, CloudLight, Occlusion }
			int[][] presetDefs = {
				new[] { 2, 2, 0, 0, 0, 0, 0, 0, 0, 0 }, // Дуже низька (1000)
				new[] { 2, 1, 1, 0, 0, 0, 0, 0, 0, 1 }, // Низька      (1500)
				new[] { 1, 1, 3, 0, 1, 0, 0, 1, 1, 1 }, // Середня     (2500)
				new[] { 0, 0, 6, 1, 2, 4, 1, 1, 1, 1 }, // Висока      (4000, AA 2x, AF 4)
				new[] { 0, 0, 8, 3, 2, 8, 1, 1, 1, 1 }, // Дуже висока (5000, AA 8x, AF 8)
			};

			Action syncPresetBar = delegate ()
			{
				int matched = -1;
				for (int p = 0; p < presetDefs.Length; ++p)
				{
					int[] d = presetDefs[p];
					if (ctrlTex.Selected == d[0] &&
						ctrlShadow.Selected == d[1] &&
						ctrlParticles.Index == d[2] &&
						ctrlAA.Selected == d[3] &&
						ctrlFilter.Selected == d[4] &&
						(ctrlHeat.Selected == 0) == (d[6] == 1) &&
						(ctrlAnim.Selected == 0) == (d[7] == 1) &&
						(ctrlCloud.Selected == 0) == (d[8] == 1) &&
						(ctrlOcc.Selected == 0) == (d[9] == 1))
					{
						matched = p;
						break;
					}
				}
				presetBar.Selected = matched;
			};

			string tr = options.Get("TextureReduction") ?? "0";
			ctrlTex = OptChoice(2, ref y, "Якість текстур", null, new[] { "Висока", "Середня", "Низька" },
				tr == "2" ? 2 : tr == "1" ? 1 : 0, i => { options.SetCustomGraphics("TextureReduction", i.ToString()); syncPresetBar(); });

			bool sh3d = options.GetBool("UseShadowVolumes", true);
			bool sh2d = options.GetBool("UseShadowDecals", true);
			int shIdx = sh3d ? 0 : sh2d ? 1 : 2;
			ctrlShadow = OptChoice(2, ref y, "Тіні", "Прості або вимкнені тіні піднімають FPS у боях", new[] { "Об'ємні", "Прості", "Вимк." },
				shIdx, i => {
					options.SetCustomGraphics("UseShadowVolumes", i == 0 ? "yes" : "no");
					options.SetCustomGraphics("UseShadowDecals", i <= 1 ? "yes" : "no");
					syncPresetBar();
				});

			ctrlParticles = Step(2, ref y, "Частинок не більше", null, particles, Nearest(particles, options.Get("MaxParticleCount") ?? "4000"),
				v => { options.SetCustomGraphics("MaxParticleCount", v); syncPresetBar(); }, true);

			string aa = options.Get("AntiAliasing") ?? "0";
			int aaIdx = aa == "8" ? 3 : aa == "4" ? 2 : aa == "2" ? 1 : 0;
			ctrlAA = OptChoice(2, ref y, "Згладжування (AA)", null, new[] { "Вимк.", "2×", "4×", "8×" },
				aaIdx, i => { options.Set("AntiAliasing", i == 0 ? "0" : (1 << i).ToString()); syncPresetBar(); });

			string tf = options.Get("TextureFilter") ?? "Bilinear";
			int tfIdx = tf.Equals("Anisotropic", StringComparison.OrdinalIgnoreCase) ? 2 : tf.Equals("Trilinear", StringComparison.OrdinalIgnoreCase) ? 1 : 0;
			ctrlFilter = OptChoice(2, ref y, "Фільтрація текстур", null, new[] { "Білінійна", "Трилінійна", "Анізотропна" },
				tfIdx, i => {
					options.Set("TextureFilter", i == 2 ? "Anisotropic" : i == 1 ? "Trilinear" : "Bilinear");
					if (i == 2 && string.IsNullOrEmpty(options.Get("AnisotropyLevel"))) options.Set("AnisotropyLevel", "4");
					syncPresetBar();
				});

			ctrlHeat = OptChoice(2, ref y, "Ефекти тепла", null, new[] { "Увімкнено", "Вимкнено" },
				options.GetBool("HeatEffects", true) ? 0 : 1, i => { options.SetCustomGraphics("HeatEffects", i == 0 ? "yes" : "no"); syncPresetBar(); });

			ctrlAnim = OptChoice(2, ref y, "Додаткові анімації", null, new[] { "Увімкнено", "Вимкнено" },
				options.GetBool("ExtraAnimations", true) ? 0 : 1, i => { options.SetCustomGraphics("ExtraAnimations", i == 0 ? "yes" : "no"); syncPresetBar(); });

			ctrlCloud = OptChoice(2, ref y, "Хмари та освітлення", null, new[] { "Увімкнено", "Вимкнено" },
				options.GetBool("UseCloudMap", true) ? 0 : 1, i => {
					options.SetCustomGraphics("UseCloudMap", i == 0 ? "yes" : "no");
					options.SetCustomGraphics("UseLightMap", i == 0 ? "yes" : "no");
					syncPresetBar();
				});

			ctrlOcc = OptChoice(2, ref y, "Прозорість за будівлями", null, new[] { "Увімкнено", "Вимкнено" },
				options.GetBool("BuildingOcclusion", true) ? 0 : 1, i => { options.SetCustomGraphics("BuildingOcclusion", i == 0 ? "yes" : "no"); syncPresetBar(); }, false);

			presetBar.Changed += delegate
			{
				int p = presetBar.Selected;
				if (p < 0 || p >= presetDefs.Length) return;
				try
				{
					int[] d = presetDefs[p];
					options.SetCustomGraphics("TextureReduction", d[0].ToString());
					options.SetCustomGraphics("UseShadowVolumes", d[1] == 0 ? "yes" : "no");
					options.SetCustomGraphics("UseShadowDecals", d[1] <= 1 ? "yes" : "no");
					options.SetCustomGraphics("MaxParticleCount", particles[d[2]]);
					options.Set("AntiAliasing", d[3] == 0 ? "0" : (1 << d[3]).ToString());
					options.Set("TextureFilter", d[4] == 2 ? "Anisotropic" : d[4] == 1 ? "Trilinear" : "Bilinear");
					if (d[5] > 0) options.Set("AnisotropyLevel", d[5].ToString());
					options.SetCustomGraphics("HeatEffects", d[6] == 1 ? "yes" : "no");
					options.SetCustomGraphics("ExtraAnimations", d[7] == 1 ? "yes" : "no");
					options.SetCustomGraphics("UseCloudMap", d[8] == 1 ? "yes" : "no");
					options.SetCustomGraphics("UseLightMap", d[8] == 1 ? "yes" : "no");
					options.SetCustomGraphics("BuildingOcclusion", d[9] == 1 ? "yes" : "no");

					ctrlTex.Selected = d[0];
					ctrlShadow.Selected = d[1];
					ctrlParticles.Index = d[2];
					ctrlAA.Selected = d[3];
					ctrlFilter.Selected = d[4];
					ctrlHeat.Selected = d[6] == 1 ? 0 : 1;
					ctrlAnim.Selected = d[7] == 1 ? 0 : 1;
					ctrlCloud.Selected = d[8] == 1 ? 0 : 1;
					ctrlOcc.Selected = d[9] == 1 ? 0 : 1;
					Note("Пресет «" + presetBar.Options[p] + "» збережено в Options.ini.");
				}
				catch (Exception ex) { Note("Не вдалося записати Options.ini: " + ex.Message, true); }
			};
			syncPresetBar();

			pages[2].SetContentHeight(y + Theme.S(12));
			ShowPage(0);
		}

		void AddGroup(int page, ref int y, string title)
		{
			int padX = Theme.S(10);
			SectionHeader hdr = new SectionHeader(title, Theme.Panel);
			hdr.Bounds = new Rectangle(padX, y, pages[page].ContentWidth - padX * 2, Theme.S(22));
			pages[page].Inner.Controls.Add(hdr);
			y += Theme.S(26);
		}

		void AddRow(int page, ref int y, string title, string hint, Control control, bool divider)
		{
			SettingRow row = new SettingRow(title, hint, control, pages[page].ContentWidth);
			row.DrawDivider = divider;
			row.Location = new Point(0, y);
			pages[page].Inner.Controls.Add(row);
			y += row.Height;
		}

		void Choice(int page, ref int y, string title, string hint, string[] opts, int sel, Action<int> apply, bool divider = true)
		{
			Segmented s = new Segmented { Options = opts, Selected = sel };
			s.Changed += delegate
			{
				try { apply(s.Selected); settings.Save(); Note("Збережено. Діє з наступного запуску."); }
				catch (Exception ex) { Note("Не вдалося зберегти: " + ex.Message, true); }
			};
			AddRow(page, ref y, title, hint, s, divider);
		}

		Segmented OptChoice(int page, ref int y, string title, string hint, string[] opts, int sel, Action<int> apply, bool divider = true)
		{
			Segmented s = new Segmented { Options = opts, Selected = sel, Enabled = options.Exists };
			s.Changed += delegate
			{
				try { apply(s.Selected); Note("Збережено в Options.ini."); }
				catch (Exception ex) { Note("Не вдалося записати Options.ini: " + ex.Message, true); }
			};
			AddRow(page, ref y, title, hint, s, divider);
			return s;
		}

		Stepper Step(int page, ref int y, string title, string hint, string[] values, int index, Action<string> apply, bool enabled, bool divider = true)
		{
			Stepper s = new Stepper { Values = values, Index = index < 0 ? Math.Max(0, values.Length - 1) : index };
			s.Enabled = enabled && options.Exists && values.Length > 0;
			s.Changed += delegate
			{
				try { apply(s.Value); Note("Збережено в Options.ini."); }
				catch (Exception ex) { Note("Не вдалося записати Options.ini: " + ex.Message, true); }
			};
			AddRow(page, ref y, title, hint, s, divider);
			return s;
		}

		static int Nearest(string[] values, string current)
		{
			int v;
			if (current == null || !int.TryParse(current, out v)) return -1;
			int best = 0;
			for (int i = 0; i < values.Length; ++i)
				if (Math.Abs(int.Parse(values[i]) - v) < Math.Abs(int.Parse(values[best]) - v)) best = i;
			return best;
		}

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
			return sizes.OrderBy(s => s.Width).ThenBy(s => s.Height).Select(s => s.Width + "×" + s.Height).ToArray();
		}

		void ShowPage(int page)
		{
			for (int i = 0; i < pages.Length; ++i) pages[i].Visible = i == page;
		}

		string note;
		bool noteIsError;
		DateTime noteTime;
		void Note(string text, bool error = false) { note = text; noteIsError = error; noteTime = DateTime.Now; RefreshState(); }

		void RefreshState()
		{
			bool running = Game.Running("generals");
			bool oldLauncher = Process.GetProcessesByName("Contra_Launcher").Length > 0;
			launch.Enabled = !running && !oldLauncher && !updateBusy;
			if (running)
			{
				launch.Text = "ГРА ПРАЦЮЄ";
				statusCard.Headline = "Гра запущена";
				statusCard.Accent = Theme.Success;
			}
			else if (oldLauncher)
			{
				launch.Text = "ЗАПУСТИТИ ГРУ";
				statusCard.Headline = "Закрийте старий лаунчер Contra";
				statusCard.Accent = Theme.Danger;
			}
			else
			{
				launch.Text = "ЗАПУСТИТИ ГРУ";
				if (gameStarted)
				{
					gameStarted = false;
					WindowState = FormWindowState.Normal;
					Activate();
				}
				if (note != null && (DateTime.Now - noteTime).TotalSeconds < 6)
				{
					statusCard.Headline = note;
					statusCard.Accent = noteIsError ? Theme.Danger : Theme.Amber;
				}
				else
				{
					bool hasCtr = File.Exists(game.F("generals.ctr"));
					statusCard.Headline = hasCtr ? "Готово до запуску" : "Немає generals.ctr — запустіть build_all.py";
					statusCard.Accent = hasCtr ? Theme.Success : Theme.Danger;
				}
			}
			statusCard.Detail = "Версія " + game.ModVersion() + " · збірка " + game.BuildId();
			bool dxOk;
			string dx = game.LastDX11(out dxOk);
			statusCard.DxLine = dx ?? "";
			statusCard.DxColor = dxOk ? Theme.Success : Theme.Amber;
			statusCard.Invalidate();
		}

		void StartGame()
		{
			if (Game.Running("generals")) { RefreshState(); return; }
			try
			{
				settings.Save();
				game.EnableParts(settings);
				game.InstallExe();
				string modeArg = settings.Get("Borderless") ? "-borderless " : settings.Get("Windowed") ? "-win " : "";
				string args = modeArg + (settings.Get("Quickstart") ? "-quickstart -nologo" : "");
				ProcessStartInfo psi = new ProcessStartInfo(game.F("generals.exe"), args.Trim());
				psi.WorkingDirectory = game.Dir;
				psi.UseShellExecute = true;
				Process.Start(psi);
				gameStarted = true;
				WindowState = FormWindowState.Minimized;
				Note("Запускаю гру...");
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
			if (!File.Exists(exe)) { Note("WorldBuilder не знайдено в папці гри.", true); return; }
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
					return;
				}
				catch (Exception ex) { Note(ex.Message, true); return; }
			}
			string profDir = game.F("Contra_S\\Profiler");
			if (Directory.Exists(profDir)) Open(profDir);
			else Note("Профайлер ще не створював звітів.", true);
		}

		void Open(string dir)
		{
			try { Process.Start("explorer.exe", "\"" + dir + "\""); }
			catch (Exception ex) { Note(ex.Message, true); }
		}

		protected override void OnPaint(PaintEventArgs e)
		{
			Graphics g = e.Graphics;
			Theme.Prepare(g);

			// Top tactical gold accent line
			using (SolidBrush b = new SolidBrush(Theme.Amber))
				g.FillRectangle(b, 0, 0, ClientSize.Width - Theme.S(94), Math.Max(2, Theme.S(2)));

			// Brand emblem on left header
			if (emblem != null)
			{
				int esz = Theme.S(58);
				g.DrawImage(emblem, new Rectangle(Theme.S(32), Theme.S(46), esz, esz));
			}

			// Right settings chamfered panel
			int rx = Theme.S(BaseRightX);
			int ty = Theme.S(BaseTopY);
			RectangleF panelRect = new RectangleF(rx, ty, ClientSize.Width - rx - Theme.S(26), ClientSize.Height - ty - Theme.S(26));
			float cut = Theme.CutLarge * 2f;
			using (GraphicsPath p = Theme.Chamfer(panelRect, cut))
			{
				using (SolidBrush b = new SolidBrush(Theme.Panel)) g.FillPath(b, p);
				using (Pen pen = new Pen(Theme.Line, Theme.Sf(1f))) g.DrawPath(pen, p);
			}
			// Subtle gold highlight on the top-left chamfer edge of the right panel
			using (Pen gold = new Pen(Color.FromArgb(140, Theme.Amber), Theme.Sf(1.5f)))
				g.DrawLine(gold, panelRect.Left, panelRect.Top + cut, panelRect.Left + cut, panelRect.Top);

			// Outer crisp 1px window border
			using (Pen pen = new Pen(Theme.Line, 1f))
				g.DrawRectangle(pen, 0, 0, ClientSize.Width - 1, ClientSize.Height - 1);

			base.OnPaint(e);
		}

		protected override void OnMouseDown(MouseEventArgs e)
		{
			if (e.Button == MouseButtons.Left && e.Y < Theme.S(44))
			{
				ReleaseCapture();
				SendMessage(Handle, 0xA1, (IntPtr)2, IntPtr.Zero);	// WM_NCLBUTTONDOWN, HTCAPTION
			}
			base.OnMouseDown(e);
		}

		bool shotOnly;
		protected override void OnFormClosing(FormClosingEventArgs e)
		{
			watch.Stop();
			if (!shotOnly)
			{
				settings.Save();
				if (!Game.Running("generals"))
				{
					game.ResetAll();
					game.RestoreVanillaOptions();
				}
			}
			if (emblem != null) emblem.Dispose();
			base.OnFormClosing(e);
		}

		/// Test: "--shot file.png [tab] [scrollY]" draws the window into a picture; no game file is touched.
		public void SaveShot(string file, int tab, int scrollY)
		{
			shotOnly = true;
			tabs.Selected = tab;
			ShowPage(tab);
			if (scrollY > 0) pages[tab].SetScroll(Theme.S(scrollY));
			Show();
			Application.DoEvents();
			using (Bitmap bmp = new Bitmap(ClientSize.Width, ClientSize.Height))
			{
				DrawToBitmap(bmp, new Rectangle(Point.Empty, ClientSize));
				bmp.Save(file, System.Drawing.Imaging.ImageFormat.Png);
			}
			Close();
		}
	}

	static class Program
	{
		[STAThread]
		static int Main(string[] args)
		{
			Application.EnableVisualStyles();
			Application.SetCompatibleTextRenderingDefault(false);

			string dir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
			for (int i = 0; i < 4 && dir != null && !File.Exists(Path.Combine(dir, "generals.ctr")); ++i) dir = Path.GetDirectoryName(dir);
			if (dir == null || !File.Exists(Path.Combine(dir, "generals.ctr")))
			{
				MessageBox.Show("Не знайдено папку гри (generals.ctr). Лаунчер має лежати в Contra_S\\Launcher у папці гри.", "Generals SX");
				return 1;
			}
			Directory.SetCurrentDirectory(dir);
			Game game = new Game(dir);

			float? scaleArg = null;
			int si = Array.IndexOf(args, "--scale");
			float parsedScale;
			if (si >= 0 && si + 1 < args.Length && float.TryParse(args[si + 1], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out parsedScale))
				scaleArg = parsedScale;

			int shot = Array.IndexOf(args, "--shot");
			if (shot >= 0 && shot + 1 < args.Length)
			{
				MainForm f = new MainForm(game, false, scaleArg);
				int tab = (shot + 2 < args.Length && !args[shot + 2].StartsWith("--")) ? int.Parse(args[shot + 2]) : 0;
				int sy = (shot + 3 < args.Length && !args[shot + 3].StartsWith("--")) ? int.Parse(args[shot + 3]) : 0;
				f.SaveShot(args[shot + 1], tab, sy);
				return 0;
			}

			if (Process.GetProcessesByName("Contra_Launcher").Length > 0)
			{
				MessageBox.Show("Відкритий старий лаунчер Contra. Закрийте його і запустіть Generals SX ще раз.", "Generals SX");
				return 0;
			}

			bool created;
			using (Mutex mutex = new Mutex(true, "ContraSXModern_Launcher", out created))
			{
				if (!created) { MessageBox.Show("Лаунчер Generals SX уже відкритий.", "Generals SX"); return 0; }
				Application.Run(new MainForm(game, true, scaleArg));
			}
			return 0;
		}
	}
}
