using System;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace AortaSetup
{
    // Draw at half resolution. The sky, ridges and lake share a limited palette.
    internal sealed class Night
    {
        const int W = 310, H = 332, Water = 105, Paper = 0x151317;
        readonly int[] pixels = new int[W * H];
        readonly Random random = new Random(179);
        static readonly int[] Bayer = { 0,8,2,10, 12,4,14,6, 3,11,1,9, 15,7,13,5 };
        static readonly int[] Sky = {
            0x170f20,0x231329,0x38142e,0x52132e,0x77152f,0x9e1432,
            0xca193a,0xee2941,0xff4c4b,0xff795b,0xffb473
        };

        void Dot(int x, int y, int color)
        {
            if (x >= 0 && x < W && y >= 0 && y < H) pixels[y*W+x] = color;
        }

        double Dither(int x, int y)
        {
            return (Bayer[(y&3)*4 + (x&3)] + random.NextDouble()*5 - 2) / 16;
        }

        static int Sample(int[] colors, double n)
        {
            return colors[Math.Max(0, Math.Min(colors.Length-1,(int)n))];
        }

        void SkyAndLake()
        {
            for (int y=0; y<H; y++) {
                double jitter = random.NextDouble() - .5;
                for (int x=0; x<W; x++) {
                    int dx = x-W/2, dy = y-66;
                    double d = Math.Sqrt(dx*dx + dy*dy);
                    double light = Dither(x,y);
                    int color = Paper;
                    if (y < Water) {
                        double cloud = Math.Sin(.044*x+y*.55) + .48*Math.Sin(.134*x-y*.67);
                        double band = Math.Max(0, cloud + jitter - .68);
                        double t = .086*y + 3.4*Math.Exp(-d/33) - Math.Abs(dx)*.009;
                        color = Sample(Sky, t + light + band * .83);
                        if (d < 31) {
                            int[] disc = { 0xff3950,0xff5e52,0xff815a,0xffa56a,0xffc881,0xffe0a5 };
                            color = Sample(disc, 2.8 - dy*.073 + light - .52*band);
                            if (d>30 && y<73) color = 0xffe2aa;
                        }
                    } else if (y < 158) {
                        double v = y-Water;
                        double reflection = Math.Exp(-Math.Pow((dx+13*jitter)/(10+v*.65),2));
                        double ripple = .6*Math.Sin(.2*x+y*3) + 1.5*jitter + .33*Math.Cos(.82*x-y);
                        color = Sample(Sky, 5.9 - v*.18 + 4.7*reflection + ripple + light);
                        if (v + 8*light > 42) color = Paper;
                    }
                    Dot(x,y,color);
                }
            }
            for (int i=0; i<172; i++) {
                int x=random.Next(W), y=random.Next(72);
                if (Math.Abs(x-155)<39 || y<26 && (x<52 || x>274)) continue;
                Dot(x,y,random.Next(4)==0 ? 0xffcbab : 0xb5556f);
            }
            foreach (var point in new[]{(58,36), (247,47), (109,28), (200,59), (78,63)}) {
                int x=point.Item1, y=point.Item2;
                for(int a=-2;a<=2;a++){
                    Dot(x,y+a,0xff9188);
                    if(Math.Abs(a)<2) Dot(x+a,y,0xffc191);
                }
                Dot(x,y,0xffedd0);
            }
        }

        void Pine(int x, int y, int h, int color)
        {
            for(int j=0;j<h;j++){
                int spread=(int)(j*(.12+random.NextDouble()*.105));
                for(int k=-spread;k<=spread;k++)
                    if(k==0 || random.Next(5)!=0) Dot(x+k,y-h+j+Math.Abs(k)/2,color);
            }
        }

        void Ridge(int layer, int color, int shadow)
        {
            double drift=0;
            for(int x=0;x<W;x++) {
                int dx=Math.Abs(x-W/2);
                drift=drift*.84 + random.NextDouble()*2-1;
                double edge=dx/155.0;
                double ridges = 3*Math.Sin(.10*x+layer*2) + 5*Math.Cos(.039*x-layer) + drift;
                int y=(int)(100+layer*10 - (48+layer*3)*edge*edge + ridges);
                int bottom=Water + layer*9;
                if (layer==3) {
                    y=(int)(156 - 66*Math.Pow(edge,.8) + ridges*.7);
                    bottom=166;
                }
                if(y>=bottom) continue;
                if(layer>0 && random.Next(3)==0) {
                    int size=random.Next(2,6+layer*layer*3);
                    Pine(x,y+2,(int)(size*(.4+edge)),color);
                }
                for(int j=y;j<=bottom;j++) {
                    int c = (j-y)*.10 + Dither(x,j) > 1.48 ? shadow : color;
                    Dot(x,j,c);
                }
            }
        }

        internal BitmapSource Draw()
        {
            SkyAndLake();
            Ridge(0,0x921735,0x6b132e);
            Ridge(1,0x511329,0x3a1024);
            Ridge(2,0x2a1120,0x21101d);
            Ridge(3,Paper,Paper);
            for(int y=0;y<H;y++)
                for(int x=0;x<W;x++) {
                    if(pixels[y*W+x]==Paper) {
                        int grain = random.Next(6)==0 ? random.Next(-2,3) : 0;
                        pixels[y*W+x] += grain*0x010101;
                    }
                }
            var image = BitmapSource.Create(W,H,96,96,PixelFormats.Bgr32,null,pixels,W*4);
            image.Freeze();
            return image;
        }
    }
}
