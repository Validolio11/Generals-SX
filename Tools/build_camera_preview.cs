// Contra SX launcher: the picture behind the camera height gauge (Launcher\CameraPreview.jpg).
// Draws real Contra units (W3D models, DDS textures and a terrain TGA straight from the game archives) as the game camera
// sees them: pitch 37.5 degrees, 50 degrees across. The launcher scales the picture to the size a unit has on the player's
// own screen at the chosen camera height, so PixelsPerUnit below must stay equal to CameraView.PixelsPerUnit there.
// Build and run: Contra_S\Tools\build_camera_preview.bat. Read-only for the game files.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;

struct V3
{
	public double X, Y, Z;
	public V3(double x, double y, double z) { X = x; Y = y; Z = z; }
	public static V3 operator +(V3 a, V3 b) { return new V3(a.X + b.X, a.Y + b.Y, a.Z + b.Z); }
	public static V3 operator -(V3 a, V3 b) { return new V3(a.X - b.X, a.Y - b.Y, a.Z - b.Z); }
	public static V3 operator *(V3 a, double k) { return new V3(a.X * k, a.Y * k, a.Z * k); }
	public double Dot(V3 b) { return X * b.X + Y * b.Y + Z * b.Z; }
	public V3 Cross(V3 b) { return new V3(Y * b.Z - Z * b.Y, Z * b.X - X * b.Z, X * b.Y - Y * b.X); }
	public V3 Unit() { double l = Math.Sqrt(Dot(this)); return l > 0 ? this * (1 / l) : this; }
}

struct M34	// rotation rows + translation
{
	public V3 A, B, C, T;
	public V3 Rot(V3 v) { return new V3(A.Dot(v), B.Dot(v), C.Dot(v)); }
	public V3 Mul(V3 v) { return Rot(v) + T; }
	public static M34 FromQuat(double x, double y, double z, double w, V3 t)
	{
		M34 m;
		m.A = new V3(1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w));
		m.B = new V3(2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w));
		m.C = new V3(2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y));
		m.T = t;
		return m;
	}
	public static M34 operator *(M34 p, M34 c)
	{
		V3 cx = new V3(c.A.X, c.B.X, c.C.X), cy = new V3(c.A.Y, c.B.Y, c.C.Y), cz = new V3(c.A.Z, c.B.Z, c.C.Z);
		M34 m;
		m.A = new V3(p.A.Dot(cx), p.A.Dot(cy), p.A.Dot(cz));
		m.B = new V3(p.B.Dot(cx), p.B.Dot(cy), p.B.Dot(cz));
		m.C = new V3(p.C.Dot(cx), p.C.Dot(cy), p.C.Dot(cz));
		m.T = p.Mul(c.T);
		return m;
	}
}

class Tex
{
	public int W, H;
	public byte[] Px;	// RGBA
	public void Sample(double u, double v, double[] o)	// bilinear, wrapped
	{
		double x = (u - Math.Floor(u)) * W - 0.5, y = (v - Math.Floor(v)) * H - 0.5;
		int x0 = (int)Math.Floor(x), y0 = (int)Math.Floor(y);
		double fx = x - x0, fy = y - y0;
		for (int c = 0; c < 4; ++c) o[c] = 0;
		for (int j = 0; j < 2; ++j)
			for (int i = 0; i < 2; ++i)
			{
				int p = ((((y0 + j) % H + H) % H) * W + ((x0 + i) % W + W) % W) * 4;
				double k = (i == 0 ? 1 - fx : fx) * (j == 0 ? 1 - fy : fy);
				for (int c = 0; c < 4; ++c) o[c] += Px[p + c] * k;
			}
	}

	public static Tex Dds(byte[] d)
	{
		Tex t = new Tex { H = BitConverter.ToInt32(d, 12), W = BitConverter.ToInt32(d, 16) };
		string fourcc = Encoding.ASCII.GetString(d, 84, 4);
		t.Px = new byte[t.W * t.H * 4];
		int o = 128;
		if (!fourcc.StartsWith("DXT"))
		{
			int bytes = BitConverter.ToInt32(d, 88) / 8;
			for (int i = 0; i < t.W * t.H; ++i)
			{
				t.Px[i * 4] = d[o + 2]; t.Px[i * 4 + 1] = d[o + 1]; t.Px[i * 4 + 2] = d[o]; t.Px[i * 4 + 3] = bytes == 4 ? d[o + 3] : (byte)255;
				o += bytes;
			}
			return t;
		}
		bool dxt1 = fourcc == "DXT1";
		int[,] col = new int[4, 3];
		for (int by = 0; by < t.H; by += 4)
			for (int bx = 0; bx < t.W; bx += 4)
			{
				int a0 = o;
				if (!dxt1) o += 8;
				int c0 = BitConverter.ToUInt16(d, o), c1 = BitConverter.ToUInt16(d, o + 2);
				uint bits = BitConverter.ToUInt32(d, o + 4);
				o += 8;
				for (int k = 0; k < 2; ++k)
				{
					int c = k == 0 ? c0 : c1;
					col[k, 0] = ((c >> 11) & 31) * 255 / 31; col[k, 1] = ((c >> 5) & 63) * 255 / 63; col[k, 2] = (c & 31) * 255 / 31;
				}
				bool four = !dxt1 || c0 > c1;
				for (int c = 0; c < 3; ++c)
				{
					col[2, c] = four ? (2 * col[0, c] + col[1, c]) / 3 : (col[0, c] + col[1, c]) / 2;
					col[3, c] = four ? (col[0, c] + 2 * col[1, c]) / 3 : 0;
				}
				for (int i = 0; i < 16; ++i)
				{
					int x = bx + i % 4, y = by + i / 4, s = (int)(bits >> (i * 2)) & 3, a = 255;
					if (dxt1) a = !four && s == 3 ? 0 : 255;
					else if (fourcc == "DXT3") a = ((d[a0 + i / 2] >> (i % 2 * 4)) & 15) * 17;
					else
					{
						int e0 = d[a0], e1 = d[a0 + 1];
						ulong ab = 0;
						for (int k = 0; k < 6; ++k) ab |= (ulong)d[a0 + 2 + k] << (8 * k);
						int q = (int)(ab >> (3 * i)) & 7;
						a = q == 0 ? e0 : q == 1 ? e1 : e0 > e1 ? ((8 - q) * e0 + (q - 1) * e1) / 7 : q == 6 ? 0 : q == 7 ? 255 : ((6 - q) * e0 + (q - 1) * e1) / 5;
					}
					if (x >= t.W || y >= t.H) continue;
					int p = (y * t.W + x) * 4;
					t.Px[p] = (byte)col[s, 0]; t.Px[p + 1] = (byte)col[s, 1]; t.Px[p + 2] = (byte)col[s, 2]; t.Px[p + 3] = (byte)a;
				}
			}
		return t;
	}

	public static Tex Tga(byte[] d)
	{
		int type = d[2], bytes = d[16] / 8, o = 18 + d[0];
		Tex t = new Tex { W = BitConverter.ToInt16(d, 12), H = BitConverter.ToInt16(d, 14) };
		bool topDown = (d[17] & 0x20) != 0;
		t.Px = new byte[t.W * t.H * 4];
		int i = 0, n = t.W * t.H;
		while (i < n)
		{
			int run = 1; bool rle = false;
			if (type == 10) { run = (d[o] & 127) + 1; rle = (d[o] & 128) != 0; ++o; }
			for (int k = 0; k < run && i < n; ++k, ++i)
			{
				int y = i / t.W, p = ((topDown ? y : t.H - 1 - y) * t.W + i % t.W) * 4;
				t.Px[p] = d[o + 2]; t.Px[p + 1] = d[o + 1]; t.Px[p + 2] = d[o]; t.Px[p + 3] = bytes == 4 ? d[o + 3] : (byte)255;
				if (!rle) o += bytes;
			}
			if (rle) o += bytes;
		}
		return t;
	}
}

class Tri
{
	public V3[] P = new V3[3], N = new V3[3];
	public double[] U = new double[3], V = new double[3];
	public Tex Tex;
	public Color Tint = Color.White;
}

static class Program
{
	// Must match CameraView in ContraSXLauncher.cs.
	const double PixelsPerUnit = 5.0;
	const double ViewW = 600, ViewH = 340;		// what the picture covers, in game units across the line of sight at the target
	const double Pitch = 37.5, RenderHeight = 480;	// GameData.ini CameraPitch; the height only sets how strong the perspective is
	const int SS = 2;

	static string game;
	static readonly Dictionary<string, KeyValuePair<string, long[]>> files = new Dictionary<string, KeyValuePair<string, long[]>>();

	static uint Be(byte[] d, int o) { return (uint)(d[o] << 24 | d[o + 1] << 16 | d[o + 2] << 8 | d[o + 3]); }

	static void Index(string dir0)
	{
		foreach (string f in Directory.GetFiles(dir0).OrderBy(x => Path.GetFileName(x), StringComparer.OrdinalIgnoreCase))
		{
			string ext = Path.GetExtension(f).ToLowerInvariant(), name = Path.GetFileName(f);
			if ((ext != ".big" && ext != ".ctr") || name.StartsWith("!!!") || name.Contains("_Disable")) continue;
			using (FileStream s = File.OpenRead(f))
			{
				byte[] h = new byte[16];
				if (s.Read(h, 0, 16) < 16 || h[0] != 'B' || h[1] != 'I' || h[2] != 'G') continue;
				byte[] dir = new byte[Be(h, 12)];
				s.Read(dir, 0, dir.Length);
				int o = 0;
				for (uint n = Be(h, 8); n > 0 && o + 9 < dir.Length; --n)
				{
					long off = Be(dir, o), size = Be(dir, o + 4);
					int e = Array.IndexOf(dir, (byte)0, o + 8);
					string key = Encoding.ASCII.GetString(dir, o + 8, e - o - 8).ToLowerInvariant().Replace('/', '\\');
					if (!files.ContainsKey(key)) files[key] = new KeyValuePair<string, long[]>(f, new[] { off, size });
					o = e + 1;
				}
			}
		}
	}

	static byte[] Load(string key)
	{
		KeyValuePair<string, long[]> e;
		if (!files.TryGetValue(key.ToLowerInvariant(), out e)) return null;
		using (FileStream s = File.OpenRead(e.Key))
		{
			byte[] d = new byte[e.Value[1]];
			s.Position = e.Value[0];
			int got = 0;
			while (got < d.Length) { int n = s.Read(d, got, d.Length - got); if (n <= 0) break; got += n; }
			return d;
		}
	}

	static readonly Dictionary<string, Tex> texCache = new Dictionary<string, Tex>();
	static Tex Texture(string name)
	{
		string b = Path.GetFileNameWithoutExtension(name).ToLowerInvariant();
		Tex t;
		if (texCache.TryGetValue(b, out t)) return t;
		byte[] d = Load("art\\textures\\" + b + ".dds");
		if (d != null) t = Tex.Dds(d);
		else if ((d = Load("art\\textures\\" + b + ".tga")) != null) t = Tex.Tga(d);
		Console.WriteLine("  texture " + b + (t == null ? " MISSING" : " " + t.W + "x" + t.H));
		return texCache[b] = t;
	}

	static IEnumerable<KeyValuePair<int, int[]>> Chunks(byte[] d, int o, int end)
	{
		while (o + 8 <= end)
		{
			int id = BitConverter.ToInt32(d, o), size = BitConverter.ToInt32(d, o + 4) & 0x7FFFFFFF;
			yield return new KeyValuePair<int, int[]>(id, new[] { o + 8, o + 8 + size });
			o += 8 + size;
		}
	}
	static string Str(byte[] d, int o, int n) { string s = Encoding.ASCII.GetString(d, o, n); int z = s.IndexOf('\0'); return z >= 0 ? s.Substring(0, z) : s; }
	static V3 Vec(byte[] d, int o) { return new V3(BitConverter.ToSingle(d, o), BitConverter.ToSingle(d, o + 4), BitConverter.ToSingle(d, o + 8)); }

	static readonly List<Tri> tris = new List<Tri>();

	/// Adds a model at (x, y), turned by deg; turretDeg turns the TURRET01 bone.
	static void AddModel(string model, double x, double y, double deg, double turretDeg, Color house)
	{
		byte[] d = Load("art\\w3d\\" + model + ".w3d");
		if (d == null) { Console.WriteLine("no model " + model); return; }
		double r = deg * Math.PI / 180;
		M34 place = M34.FromQuat(0, 0, Math.Sin(r / 2), Math.Cos(r / 2), new V3(x, y, 0));
		List<M34> bones = new List<M34>();
		Dictionary<string, int> boneOf = new Dictionary<string, int>();
		foreach (KeyValuePair<int, int[]> c in Chunks(d, 0, d.Length))
			if (c.Key == 0x100)
			{
				foreach (KeyValuePair<int, int[]> s in Chunks(d, c.Value[0], c.Value[1]))
					if (s.Key == 0x102)
						for (int o = s.Value[0]; o + 60 <= s.Value[1]; o += 60)
						{
							int parent = BitConverter.ToInt32(d, o + 16);
							M34 m = M34.FromQuat(BitConverter.ToSingle(d, o + 44), BitConverter.ToSingle(d, o + 48), BitConverter.ToSingle(d, o + 52), BitConverter.ToSingle(d, o + 56), Vec(d, o + 20));
							if (Str(d, o, 16).Equals("TURRET01", StringComparison.OrdinalIgnoreCase))
							{
								double a = turretDeg * Math.PI / 180;
								m = m * M34.FromQuat(0, 0, Math.Sin(a / 2), Math.Cos(a / 2), new V3(0, 0, 0));
							}
							bones.Add(parent >= 0 && parent < bones.Count ? bones[parent] * m : m);
						}
			}
			else if (c.Key == 0x700)
				foreach (KeyValuePair<int, int[]> s in Chunks(d, c.Value[0], c.Value[1]))
					if (s.Key == 0x702)
						foreach (KeyValuePair<int, int[]> q in Chunks(d, s.Value[0], s.Value[1]))
							if (q.Key == 0x704) boneOf[Str(d, q.Value[0] + 4, 32).ToUpperInvariant()] = BitConverter.ToInt32(d, q.Value[0]);

		int added = 0;
		foreach (KeyValuePair<int, int[]> c in Chunks(d, 0, d.Length))
		{
			if (c.Key != 0) continue;
			string name = "", cont = "";
			V3[] p = null, n = null; int[][] t = null; List<string> texNames = new List<string>();
			double[] uv = null; int[] texIds = null; bool blended = false, firstStage = true;
			foreach (KeyValuePair<int, int[]> s in Chunks(d, c.Value[0], c.Value[1]))
			{
				int a = s.Value[0], e = s.Value[1];
				if (s.Key == 0x1F) { name = Str(d, a + 8, 16); cont = Str(d, a + 24, 16); }
				else if (s.Key == 2) p = Enumerable.Range(0, (e - a) / 12).Select(i => Vec(d, a + i * 12)).ToArray();
				else if (s.Key == 3) n = Enumerable.Range(0, (e - a) / 12).Select(i => Vec(d, a + i * 12)).ToArray();
				else if (s.Key == 0x20) t = Enumerable.Range(0, (e - a) / 32).Select(i => new[] { BitConverter.ToInt32(d, a + i * 32), BitConverter.ToInt32(d, a + i * 32 + 4), BitConverter.ToInt32(d, a + i * 32 + 8) }).ToArray();
				else if (s.Key == 0x29) blended = d[a + 3] != 0;	// DestBlend other than zero: beams, flashes, glass
				else if (s.Key == 0x30)
					foreach (KeyValuePair<int, int[]> q in Chunks(d, a, e))
						foreach (KeyValuePair<int, int[]> w in Chunks(d, q.Value[0], q.Value[1]))
							if (w.Key == 0x32) texNames.Add(Str(d, w.Value[0], w.Value[1] - w.Value[0]));
				if (s.Key == 0x38)
					foreach (KeyValuePair<int, int[]> q in Chunks(d, a, e))
						if (q.Key == 0x48 && firstStage)
						{
							firstStage = false;
							foreach (KeyValuePair<int, int[]> w in Chunks(d, q.Value[0], q.Value[1]))
								if (w.Key == 0x49) texIds = Enumerable.Range(0, (w.Value[1] - w.Value[0]) / 4).Select(i => BitConverter.ToInt32(d, w.Value[0] + i * 4)).ToArray();
								else if (w.Key == 0x4A) uv = Enumerable.Range(0, (w.Value[1] - w.Value[0]) / 4).Select(i => (double)BitConverter.ToSingle(d, w.Value[0] + i * 4)).ToArray();
						}
			}
			string up = name.ToUpperInvariant();
			if (p == null || t == null || texNames.Count == 0 || uv == null || up.StartsWith("HEADLIGHT") || up.StartsWith("MUZZLE")) continue;
			if (blended && !up.StartsWith("CHASSIS") && !up.StartsWith("TURRET")) continue;
			int bone;
			if (!boneOf.TryGetValue((cont + "." + name).ToUpperInvariant(), out bone)) { if (boneOf.Count > 0) continue; bone = 0; }
			M34 m = place * (bone < bones.Count ? bones[bone] : M34.FromQuat(0, 0, 0, 1, new V3(0, 0, 0)));
			for (int i = 0; i < t.Length; ++i)
			{
				Tri q = new Tri();
				int id = texIds == null ? 0 : texIds[texIds.Length == 1 ? 0 : i];
				q.Tex = id >= 0 && id < texNames.Count ? Texture(texNames[id]) : null;
				if (up.StartsWith("HOUSECOLOR")) q.Tint = house;
				for (int k = 0; k < 3; ++k)
				{
					int v = t[i][k];
					q.P[k] = m.Mul(p[v]); q.N[k] = m.Rot(n[v]).Unit();
					if (v * 2 + 1 < uv.Length) { q.U[k] = uv[v * 2]; q.V[k] = 1 - uv[v * 2 + 1]; }
				}
				tris.Add(q); ++added;
			}
		}
		Console.WriteLine(model + ": " + added + " triangles");
	}

	static int Main(string[] args)
	{
		game = Path.GetFullPath(args[0]).TrimEnd('\\');
		string outFile = args[1];
		Index(game);
		string generals = Path.Combine(Path.GetDirectoryName(game), "Command and Conquer Generals");	// textures Zero Hour takes from the first game
		if (Directory.Exists(generals)) Index(generals);
		Tex ground = Tex.Tga(Load("art\\terrain\\" + (args.Length > 2 ? args[2] : "tmdirt03a") + ".tga"));

		Color red = Color.FromArgb(176, 52, 40);
		AddModel("nvovrlrd", 0, 0, -38, 14, red);			// the Overlord the gauge is about
		AddModel("nvztz104", -70, 46, -32, -8, red);
		AddModel("nvztz104", 66, 62, -42, 6, red);
		AddModel("nvgatttank", -66, -50, -36, 20, red);
		AddModel("nvdragon", 74, -44, -30, -6, red);
		AddModel("nvinferno", -158, 18, -34, 0, red);
		AddModel("nvnukecn", -190, 96, -38, 0, red);
		AddModel("nvtcrawler", 8, 118, -40, 0, red);
		AddModel("nvgatttank", 150, 22, -44, -24, red);
		AddModel("nvztz104", -150, -92, -28, 4, red);
		AddModel("nvdragon", 168, -98, -36, 10, red);
		AddModel("nvztz104", 176, 118, -40, -4, red);
		AddModel("nvztz104", 24, -112, -34, 12, red);

		int w = (int)(ViewW * PixelsPerUnit) * SS, h = (int)(ViewH * PixelsPerUnit) * SS;
		double pitch = Pitch * Math.PI / 180, dist = RenderHeight / Math.Sin(pitch);
		V3 fwd = new V3(0, Math.Cos(pitch), -Math.Sin(pitch)), right = new V3(1, 0, 0), up2 = right.Cross(fwd);
		V3 eye = fwd * -dist;
		double focal = dist * PixelsPerUnit * SS;	// PixelsPerUnit at the target

		// Sun: shadow map looking down the light.
		V3 sun = new V3(-0.55, 0.35, 0.95).Unit(), sx = sun.Cross(new V3(0, 0, 1)).Unit(), sy = sx.Cross(sun);
		const int SM = 4096; const double SR = 340;
		float[] sm = new float[SM * SM];
		for (int i = 0; i < sm.Length; ++i) sm[i] = -1e9f;
		foreach (Tri t in tris)
		{
			double[] x = new double[3], y = new double[3], z = new double[3];
			for (int k = 0; k < 3; ++k) { x[k] = (t.P[k].Dot(sx) / SR + 1) * SM / 2; y[k] = (t.P[k].Dot(sy) / SR + 1) * SM / 2; z[k] = t.P[k].Dot(sun); }
			Raster(x, y, SM, SM, (px, py, a, b, c) => { float q = (float)(a * z[0] + b * z[1] + c * z[2]); if (q > sm[py * SM + px]) sm[py * SM + px] = q; });
		}
		Func<V3, double> lit = v =>
		{
			double u = (v.Dot(sx) / SR + 1) * SM / 2, q = (v.Dot(sy) / SR + 1) * SM / 2, z = v.Dot(sun) + 0.35;
			int hit = 0, all = 0;
			for (int j = -2; j <= 2; ++j)
				for (int i = -2; i <= 2; ++i)
				{
					int a = (int)u + i * 5, b = (int)q + j * 5;
					++all;
					if (a < 0 || b < 0 || a >= SM || b >= SM || sm[b * SM + a] <= z) ++hit;
				}
			return (double)hit / all;
		};

		float[] zb = new float[w * h];
		float[] rgb = new float[w * h * 3];
		System.Threading.Tasks.Parallel.For(0, h, py =>
		{
			double[] o = new double[4], o2 = new double[4];
			for (int px = 0; px < w; ++px)
			{
				V3 dir = fwd * focal + right * (px + 0.5 - w / 2.0) + up2 * (h / 2.0 - py - 0.5);
				double k = -eye.Z / dir.Z;
				V3 g = eye + dir * k;
				zb[py * w + px] = (float)(1 / (g - eye).Dot(fwd));
				// 64 texture pixels cover 20 units on the game's terrain; a second, larger sample hides the tiling
				ground.Sample(g.X * 3.2 / ground.W, -g.Y * 3.2 / ground.H, o);
				ground.Sample(g.X * 0.71 / ground.W + 0.3, g.Y * 0.71 / ground.H + 0.1, o2);
				double s = 0.46 + 0.54 * lit(g);
				for (int c = 0; c < 3; ++c) rgb[(py * w + px) * 3 + c] = (float)((o[c] * 0.72 + o2[c] * 0.28) * s);
			}
		});
		foreach (Tri t in tris)
		{
			double[] x = new double[3], y = new double[3], iz = new double[3];
			bool ok = true;
			for (int k = 0; k < 3; ++k)
			{
				V3 v = t.P[k] - eye; double z = v.Dot(fwd);
				if (z < 1) ok = false;
				iz[k] = 1 / z; x[k] = w / 2.0 + v.Dot(right) * focal / z; y[k] = h / 2.0 - v.Dot(up2) * focal / z;
			}
			if (!ok) continue;
			double[] o = new double[4];
			Tri q = t;
			Raster(x, y, w, h, (px, py, a, b, c) =>
			{
				double z = a * iz[0] + b * iz[1] + c * iz[2];
				int p = py * w + px;
				if (z <= zb[p]) return;
				double wa = a * iz[0] / z, wb = b * iz[1] / z, wc = c * iz[2] / z;
				o[0] = o[1] = o[2] = 200; o[3] = 255;
				if (q.Tex != null) q.Tex.Sample(q.U[0] * wa + q.U[1] * wb + q.U[2] * wc, q.V[0] * wa + q.V[1] * wb + q.V[2] * wc, o);
				V3 n = (q.N[0] * wa + q.N[1] * wb + q.N[2] * wc).Unit(), at = q.P[0] * wa + q.P[1] * wb + q.P[2] * wc;
				double s = 0.52 + 0.14 * Math.Max(0, n.Z) + 0.72 * Math.Max(0, n.Dot(sun)) * lit(at + n * 0.5);
				zb[p] = (float)z;
				rgb[p * 3] = (float)(o[0] * s * q.Tint.R / 255); rgb[p * 3 + 1] = (float)(o[1] * s * q.Tint.G / 255); rgb[p * 3 + 2] = (float)(o[2] * s * q.Tint.B / 255);
			});
		}

		int W = w / SS, H = h / SS;
		using (Bitmap bmp = new Bitmap(W, H, PixelFormat.Format24bppRgb))
		{
			BitmapData bd = bmp.LockBits(new Rectangle(0, 0, W, H), ImageLockMode.WriteOnly, PixelFormat.Format24bppRgb);
			byte[] line = new byte[bd.Stride];
			for (int y = 0; y < H; ++y)
			{
				for (int x = 0; x < W; ++x)
					for (int c = 0; c < 3; ++c)
					{
						double s = 0;
						for (int j = 0; j < SS; ++j) for (int i = 0; i < SS; ++i) s += Math.Min(255, rgb[((y * SS + j) * w + x * SS + i) * 3 + c]);
						line[x * 3 + 2 - c] = (byte)(s / (SS * SS));
					}
				Marshal.Copy(line, 0, new IntPtr(bd.Scan0.ToInt64() + (long)y * bd.Stride), bd.Stride);
			}
			bmp.UnlockBits(bd);
			ImageCodecInfo jpg = ImageCodecInfo.GetImageEncoders().First(e => e.MimeType == "image/jpeg");
			EncoderParameters ep = new EncoderParameters(1);
			ep.Param[0] = new EncoderParameter(System.Drawing.Imaging.Encoder.Quality, 84L);
			bmp.Save(outFile, jpg, ep);
		}
		Console.WriteLine(outFile + " " + W + "x" + H + ", " + new FileInfo(outFile).Length / 1024 + " KB");
		return 0;
	}

	static void Raster(double[] x, double[] y, int w, int h, Action<int, int, double, double, double> put)
	{
		double area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]);
		if (Math.Abs(area) < 1e-9) return;
		int x0 = Math.Max(0, (int)Math.Floor(x.Min())), x1 = Math.Min(w - 1, (int)Math.Ceiling(x.Max()));
		int y0 = Math.Max(0, (int)Math.Floor(y.Min())), y1 = Math.Min(h - 1, (int)Math.Ceiling(y.Max()));
		for (int py = y0; py <= y1; ++py)
			for (int px = x0; px <= x1; ++px)
			{
				double cx = px + 0.5, cy = py + 0.5;
				double a = ((x[1] - cx) * (y[2] - cy) - (x[2] - cx) * (y[1] - cy)) / area;
				double b = ((x[2] - cx) * (y[0] - cy) - (x[0] - cx) * (y[2] - cy)) / area;
				double c = 1 - a - b;
				if (a >= 0 && b >= 0 && c >= 0) put(px, py, a, b, c);
			}
	}
}
