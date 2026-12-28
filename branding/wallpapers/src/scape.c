/*
 * scape - renders the SUDOSOC landscapes.
 *
 *   cc -O3 -march=native -ffast-math -fopenmp scape.c -o scape -lm
 *   ./scape <scene> <width> <height> > out.ppm
 *
 * A baked heightfield is ray-marched under a single light, so every
 * picture in the set is the same world at a different hour. Rendering at
 * the target size is the point: nothing here is an enlarged bitmap.
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct { float x, y, z; } v3;
static inline v3 V(float x,float y,float z){v3 r={x,y,z};return r;}
static inline v3 add(v3 a,v3 b){return V(a.x+b.x,a.y+b.y,a.z+b.z);}
static inline v3 sub(v3 a,v3 b){return V(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline v3 mul(v3 a,float s){return V(a.x*s,a.y*s,a.z*s);}
static inline v3 had(v3 a,v3 b){return V(a.x*b.x,a.y*b.y,a.z*b.z);}
static inline float dot(v3 a,v3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline v3 nrm(v3 a){return mul(a,1.f/sqrtf(dot(a,a)+1e-12f));}
static inline v3 mixv(v3 a,v3 b,float t){return add(mul(a,1-t),mul(b,t));}
static inline float cl(float x){return x<0?0:x>1?1:x;}
static inline float ss(float a,float b,float x){x=cl((x-a)/(b-a));return x*x*(3-2*x);}

static unsigned SEED=1;
static inline float hash(int x,int y){unsigned h=x*374761393u+y*668265263u+SEED*2246822519u;h=(h^(h>>13))*1274126177u;h^=h>>16;return (h&0xffffff)/16777215.f;}
/* value noise with derivatives: the derivative is what erodes the fbm */
static v3 nd(float x,float y){int i=floorf(x),j=floorf(y);float u=x-i,v=y-j;
 float a=hash(i,j),b=hash(i+1,j),c=hash(i,j+1),d=hash(i+1,j+1);
 float su=u*u*u*(u*(u*6-15)+10),sv=v*v*v*(v*(v*6-15)+10);
 float du=30*u*u*(u*(u-2)+1),dv=30*v*v*(v*(v-2)+1);
 float k1=b-a,k2=c-a,k3=a-b-c+d;
 return V(a+k1*su+k2*sv+k3*su*sv,du*(k1+k3*sv),dv*(k2+k3*su));}
static float fbm(float x,float y,int o){float s=0,a=.5f;for(int i=0;i<o;i++){s+=a*nd(x,y).x;a*=.5f;float t=x*1.6f+y*1.2f;y=-x*1.2f+y*1.6f;x=t;}return s;}
static float ridged(float x,float y,int o){float s=0,a=.55f,dx=0,dy=0,w=1;
 for(int i=0;i<o;i++){v3 n=nd(x,y);float r=1-fabsf(2*n.x-1);r*=r;dx+=n.y*a;dy+=n.z*a;
  s+=a*r*w/(1+.55f*(dx*dx+dy*dy));w=cl(r*1.7f);a*=.5f;float t=x*1.6f+y*1.2f;y=-x*1.2f+y*1.6f;x=t;}
 return s;}

#define N 4096
#define EXT 64.f        /* the baked field covers EXT x EXT units */
static float *HF;
typedef struct{
 const char*id;unsigned seed;
 float camy,pitch,fov;           /* camera */
 float px,pz,ph,pw;              /* the one peak that is composed */
 float amp,base,valley;          /* range height, floor, how far the middle is kept clear */
 float mx,my,mr;int mkind;       /* moon: screen x,y (height units), radius, 0 full 1 eclipse 2 crescent 3 none */
 v3 mcol,zen,hor,fog,amb;        /* light and air */
 float lake,fogd,fogh,cloud,star,expo;
}scene;
static scene S;

static scene ALL[]={
 {"blood-moon",11, 2.6f,.062f,.95f, 4.6f,19.f,6.6f,6.2f, 3.0f,-.9f,3.5f, .30f,.095f,.27f,0,
  {1.f,.040f,.045f},{.004f,.006f,.012f},{.030f,.030f,.055f},{.040f,.034f,.055f},{.10f,.13f,.21f}, -9,.030f,.55f,.55f,1,1.15f},
 {"eclipse",5, 1.25f,.045f,.95f, 0,70.f,0,1, 5.0f,-1.5f,6.5f, 0,.10f,.25f,1,
  {1.f,.035f,.045f},{.003f,.004f,.009f},{.030f,.016f,.026f},{.050f,.024f,.034f},{.09f,.11f,.18f}, 0.f,.026f,.45f,.5f,1,1.15f},
 {"deep-blue",23, 2.4f,.03f,.95f, -5.2f,21.f,7.0f,6.8f, 3.2f,-1.0f,3.f, .40f,.30f,.36f,2,
  {.36f,.58f,1.f},{.003f,.006f,.016f},{.022f,.045f,.105f},{.024f,.045f,.10f},{.10f,.15f,.28f}, -9,.032f,.6f,.45f,1,1.2f},
 {"red-line",37, 4.4f,-.02f,.80f, 0,70.f,0,1, 3.9f,-1.0f,0.f, -.10f,.085f,.085f,0,
  {1.f,.055f,.05f},{.005f,.007f,.016f},{.085f,.026f,.036f},{.050f,.028f,.046f},{.10f,.14f,.24f}, -9,.050f,1.0f,.7f,.7f,1.35f},
 {"still-water",52, 1.0f,.05f,.90f, 5.5f,30.f,8.4f,8.f, 3.8f,-1.4f,5.5f, -.33f,.24f,.10f,0,
  {1.f,.060f,.055f},{.003f,.006f,.014f},{.026f,.042f,.088f},{.028f,.040f,.078f},{.10f,.15f,.27f}, 0.f,.030f,.5f,.6f,1,1.2f},
 {"ash",71, 3.2f,.0f,.85f, -3.f,20.f,6.0f,5.f, 3.8f,-1.f,2.f, .28f,.20f,.13f,0,
  {.90f,.87f,.82f},{.008f,.009f,.011f},{.060f,.063f,.070f},{.060f,.063f,.070f},{.17f,.18f,.20f}, -9,.060f,1.0f,.8f,.5f,1.1f},
};

static float height0(float x,float z){
 float wx=x+1.6f*(fbm(x*.21f+3,z*.21f,3)-.5f),wz=z+1.6f*(fbm(x*.21f,z*.21f+9,3)-.5f);
 float r=ridged(wx*.13f+7,wz*.13f+3,10);
 float far=ss(6,26,z);
 float keep=ss(.0f,1.f,(fabsf(x+.6f*sinf(z*.35f))-S.valley*.35f)/(S.valley*.9f+.01f));
 float h=S.base+S.amp*powf(r,1.25f)*1.9f*(.22f+.78f*(.35f+.65f*far)*(.35f+.65f*keep));
 float dx=(x-S.px),dz=(z-S.pz),d=sqrtf(dx*dx+dz*dz)/S.pw;
 if(d<1.6f){ /* pull a summit up out of the range, ribs and all */
  float an=atan2f(dz,dx),rib=.5f+.5f*sinf(an*5+2.2f*fbm(wx*.5f,wz*.5f,3)*4);
  float cone=powf(cl(1-d*(.86f+.20f*rib)),1.12f);
  h+=S.ph*cone*(.74f+.62f*r);}
 if(S.lake>-5)h-=2.4f*(1-ss(3.f,17.f,z))+0.9f*(1-keep);
 return h;}
static inline float H(float x,float z){float u=(x/EXT+.5f)*N,v=z/EXT*N;
 if(u<1||v<1||u>=N-2||v>=N-2)return -50;int i=u,j=v;u-=i;v-=j;float*p=HF+j*N+i;
 return (p[0]*(1-u)+p[1]*u)*(1-v)+(p[N]*(1-u)+p[N+1]*u)*v;}

static v3 moondir,moonx,moony;static float CP,SP;
static v3 sky(v3 d,int moon){
 float up=d.y;v3 c=mixv(S.hor,S.zen,ss(-.02f,.48f,up));
 float md=dot(d,moondir);float ang=acosf(md>1?1:md<-1?-1:md);
 float mr=S.mr*S.fov*.5f*2*.5f*1.f; mr=S.mr*S.fov;
 float cloud=0;
 {float k=1.f/(fabsf(up)+.16f);float f=fbm(d.x*k*1.3f+4,k*.9f+2+d.x*.4f,7);cloud=ss(.44f,.80f,f)*ss(-.02f,.10f,up)*(1-ss(.25f,.6f,up))*S.cloud;}
 /* halo */
 c=add(c,mul(S.mcol,.085f*expf(-ang*ang/(mr*mr*2.6f))+.030f*expf(-ang/(.36f))));
 /* stars */
 if(S.star>0&&up>0){float sx=atan2f(d.x,d.z)*420,sy=up*420;int i=floorf(sx),j=floorf(sy);float h=hash(i*7+1,j*13+5);
  if(h>.9972f){float ox=sx-i-.5f,oy=sy-j-.5f;float b=expf(-(ox*ox+oy*oy)*26)*(h-.9972f)/.0028f;
   c=add(c,mul(V(.75f,.80f,.95f),b*.55f*S.star*ss(.02f,.3f,up)));}}
 if(moon&&S.mkind!=3){
  float ux=dot(d,moonx)/mr,uy=dot(d,moony)/mr,r2=ux*ux+uy*uy;float px=1.6f/(mr*2160);
  if(S.mkind==1){float r=sqrtf(r2);
   if(r<1.0f)c=mul(c,1-ss(0,px*2,1.0f-r)*.985f);
   float e=fabsf(r-1.0f);float side=.62f+.38f*(uy*.6f+ .4f*sinf(atan2f(uy,ux)*2+1));
   c=add(c,mul(S.mcol,(1.9f*expf(-e*e*26000)+.55f*expf(-e*42)+.12f*expf(-e*9)*(r>1))*side));
   float e2=fabsf(r-1.34f);c=add(c,mul(S.mcol,.34f*expf(-e2*e2*90000)*cl(.15f+uy)));
  }else if(r2<1.02f){
   float r=sqrtf(r2),z=sqrtf(cl(1-r2));v3 n=V(ux,uy,z);
   float lon=ux/(1+z*.55f)*2.3f,lat=uy/(1+z*.55f)*2.3f;
   float mar=ss(.40f,.66f,fbm(lon*1.1f+5,lat*1.1f+8,6));
   float rough=fbm(lon*7+2,lat*7,6);
   /* craters: a rim and a floor per cell, three sizes */
   float cr=0;for(int o=0;o<4;o++){float f=2.2f*powf(1.9f,o),X=lon*f+o*17,Y=lat*f+o*31;int I=floorf(X),J=floorf(Y);
    for(int a=-1;a<2;a++)for(int b=-1;b<2;b++){float q=hash(I+a+91*o,J+b);if(q<.5f)continue;
     float ex=I+a+.2f+.6f*hash(I+a,J+b+77)-X,ey=J+b+.2f+.6f*hash(I+a+55,J+b)-Y,R=.10f+.30f*(q-.5f)*2;
     float t=sqrtf(ex*ex+ey*ey)/R;float lit=(ex*-.5f+ey*-.6f)/R;
     if(t<1.35f)cr+=(expf(-(t-1)*(t-1)*22)*.9f+ (t<1?lit*.55f:0))*(.55f/(1+o*.35f));}}
   float alb=.80f-.42f*mar+.34f*(rough-.5f)+.16f*cr;
   float lit;
   if(S.mkind==2){lit=ss(-.05f,.75f,dot(n,nrm(V(.80f,.50f,-.10f))));lit=lit*1.0f+.012f;}
   else lit=.30f+.70f*powf(z,.55f)*(0.62f+.38f*cl(.6f+.5f*(uy*.7f-ux*.3f)));
   v3 m=mul(S.mcol,cl(alb)*lit*1.05f);
   m=add(m,mul(V(.12f,.035f,.025f),lit*alb*(S.mkind==0)));
   float cov=ss(1+px,1-px,r);
   c=mixv(c,add(m,mul(c,.25f)),cov*(1-.62f*cloud));
   if(S.mkind==2)c=add(c,mul(S.mcol,.10f*cov*expf(-(1-r)*30)));
  }}
 /* cloud is lit from behind, brightest by the moon */
 v3 cc=add(mul(S.hor,.9f),mul(S.mcol,.24f*expf(-ang*2.6f)));
 if(S.mkind==1){float q=ang/mr;cloud*=ss(1.0f,1.25f,q);}
 return mixv(c,cc,cloud*.75f);}

static int march(v3 o,v3 d,float tmax,float*T){float t=.35f,lt=0,lh=1;
 for(int i=0;i<900&&t<tmax;i++){v3 p=add(o,mul(d,t));if(p.y>14.f&&d.y>0)return 0;float h=p.y-H(p.x,p.z);
  if(h<.0006f*t){float f=lh/(lh-h+1e-6f);t=lt+(t-lt)*f;*T=t;return 1;}
  lt=t;lh=h;t+=fmaxf(.0028f*t,h*.30f);}
 return 0;}
static float shadow(v3 p,v3 l){float r=1,t=.06f;for(int i=0;i<70&&t<18;i++){v3 q=add(p,mul(l,t));float h=q.y-H(q.x,q.z);
  if(h<-.02f)return 0;r=fminf(r,9*h/t+.12f);t+=fmaxf(.05f,h*.5f);}return cl(r);}

static v3 air(v3 c,v3 o,v3 d,float t){
 float ab=S.fogd*t;float hh=S.fogh;                       /* height fog, integrated */
 float k=fabsf(d.y)<1e-4f?1e-4f:d.y;float ex=(expf(-(o.y+1.2f)/hh)-expf(-(o.y+1.2f+k*t)/hh))*hh/k;
 float f=1-expf(-ab*.55f-ex*S.fogd*3.4f);
 float m=cl(dot(d,moondir));v3 fc=add(S.fog,mul(S.mcol,.075f*powf(m,18)+.014f*powf(m,3)));
 return mixv(c,fc,cl(f));}

static v3 land(v3 o,v3 d,float t){
 v3 p=add(o,mul(d,t));float e=fmaxf(.012f,.0011f*t);
 float hx=H(p.x+e,p.z)-H(p.x-e,p.z),hz=H(p.x,p.z+e)-H(p.x,p.z-e);v3 n=nrm(V(-hx,2*e,-hz));
 float g=fbm(p.x*9,p.z*9+p.y*4,5);
 /* fine grain bends the normal, so rock stays rock at 4K */
 float g1=fbm(p.x*34,p.z*34+p.y*27,4)-.47f,g2=fbm(p.x*34+40,p.z*34+p.y*27+9,4)-.47f;
 float fade=1/(1+t*.035f);n=nrm(add(n,V(g1*1.5f*fade,0,g2*1.5f*fade)));
 float slope=n.y;
 float snow=ss(.50f,.78f,slope+.28f*(g-.45f))*ss(-.6f,2.2f,p.y+1.2f*(g-.5f));
 v3 rock=mul(V(.105f,.108f,.120f),.45f+1.15f*g);v3 al=mixv(rock,V(.50f,.53f,.60f),snow*.72f);
 v3 l=nrm(add(moondir,V(0,.20f,0)));
 float dif=cl(dot(n,l)*.85f+.15f)*shadow(add(p,mul(n,.02f)),l);
 float wrap=cl(dot(n,nrm(V(-.55f,.62f,-.56f))));           /* the cold side, from behind the camera */
 float occ=cl(.45f+.55f*(p.y-(H(p.x+.5f,p.z)+H(p.x-.5f,p.z)+H(p.x,p.z+.5f)+H(p.x,p.z-.5f))*.25f)*1.6f+.25f);
 float rim=powf(cl(1+dot(n,d)),3.2f)*cl(dot(d,moondir));
 v3 c=had(al,add(mul(S.mcol,2.3f*dif),add(mul(S.amb,(.16f+1.05f*wrap*wrap)*occ),mul(S.hor,.7f*occ))));
 c=add(c,mul(S.mcol,rim*.26f*(.4f+snow)));
 return c;}

static v3 trace(v3 o,v3 d){float t;
 int hit=march(o,d,60,&t);
 if(S.lake>-5&&d.y<0){float tl=(S.lake-o.y)/d.y;
  if(!hit||tl<t){v3 p=add(o,mul(d,tl));
   if(tl<60){float s=1.f/(1+tl*.10f);
    float a=fbm(p.x*2.2f,p.z*7.f,4)-.47f,b=fbm(p.x*9.f+7,p.z*26.f,3)-.44f;
    v3 n=nrm(V((a*.05f+b*.035f)*s,1,(a*.10f+b*.10f)*s));
    v3 r=sub(d,mul(n,2*dot(d,n)));if(r.y<.002f)r.y=.002f;r=nrm(r);float t2;p.y+=.004f;
    v3 c=march(p,r,60,&t2)?air(land(p,r,t2),p,r,t2):sky(r,1);
    float fr=.10f+.90f*powf(1-cl(-dot(d,n)),4);
    c=add(mul(c,fr*.86f),V(.002f,.003f,.006f));
    return air(c,o,d,tl);}
  }}
 if(hit)return air(land(o,d,t),o,d,t);
 return sky(d,1);}

int main(int ac,char**av){
 if(ac<4){fprintf(stderr,"scape <scene> <w> <h>\nscenes:");for(unsigned i=0;i<sizeof ALL/sizeof*ALL;i++)fprintf(stderr," %s",ALL[i].id);fputs("\n",stderr);return 2;}
 int W=atoi(av[2]),Hh=atoi(av[3]),ok=0;
 for(unsigned i=0;i<sizeof ALL/sizeof*ALL;i++)if(!strcmp(ALL[i].id,av[1])){S=ALL[i];ok=1;}
 if(!ok)return 2;SEED=S.seed;HF=malloc(sizeof(float)*N*N);
#pragma omp parallel for schedule(dynamic,16)
 for(int j=0;j<N;j++)for(int i=0;i<N;i++)HF[j*N+i]=height0((i/(float)N-.5f)*EXT,j/(float)N*EXT);
 SEED=S.seed+100;CP=cosf(S.pitch);SP=sinf(S.pitch);
 v3 o=V(0,S.camy,.6f);float g=H(o.x,o.z)+.5f;if(S.lake<-5&&o.y<g)o.y=g;
#define RAY(u,v) nrm(V((u)*S.fov,(v)*S.fov*CP+SP,CP-(v)*S.fov*SP))
 moondir=RAY(S.mx,S.my);moonx=nrm(V(moondir.z,0,-moondir.x));moony=V(moondir.y*moonx.z-moondir.z*moonx.y,moondir.z*moonx.x-moondir.x*moonx.z,moondir.x*moonx.y-moondir.y*moonx.x);
 if(moony.y<0)moony=mul(moony,-1);
 unsigned char*out=malloc(W*Hh*3);
#pragma omp parallel for schedule(dynamic,8)
 for(int y=0;y<Hh;y++)for(int x=0;x<W;x++){v3 c=V(0,0,0);
  static const float ox[2]={.25f,-.25f},oy[2]={.25f,-.25f};
  for(int s=0;s<2;s++){float u=(x+.5f+ox[s]-W*.5f)/Hh,v=(Hh*.5f-y-.5f+oy[s])/Hh;c=add(c,trace(o,RAY(u,v)));}
  c=mul(c,.5f*S.expo);
  float u=(x-W*.5f)/W,v=(y-Hh*.5f)/Hh;float vig=1-.62f*powf(u*u*1.5f+v*v*1.2f,1.1f)*1.6f;c=mul(c,vig);
  float gr=(hash(x,y+9999)-.5f)*.010f;                      /* grain, so dark skies do not band */
  float*q=&c.x;for(int k=0;k<3;k++){float f=q[k];f=f*(1+f*.10f)/(1+f*.42f);f=powf(cl(f),1/2.2f);f=f*f*(1.9f-.9f*f)*.86f+f*.14f;f+=gr;out[(y*W+x)*3+k]=(unsigned char)(cl(f)*255+.5f);}}
 printf("P6\n%d %d\n255\n",W,Hh);fwrite(out,1,W*Hh*3,stdout);return 0;}
