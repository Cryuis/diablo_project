/* Renders the big-map scenery sprites in the game's own isometric angle.
 *
 *   gcc -O3 -march=native -ffast-math -fopenmp scenery_render.c -lm -o render
 *   ./render <sprite> <frame> out.raw     (see make_world_sprites.py)
 *
 * One world unit is one tile: x runs down-right, y runs down-left, z is up.
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct { float x, y, z; } V;
static V v(float x, float y, float z) { V r = {x, y, z}; return r; }
static V add(V a, V b) { return v(a.x+b.x, a.y+b.y, a.z+b.z); }
static V sub(V a, V b) { return v(a.x-b.x, a.y-b.y, a.z-b.z); }
static V mul(V a, float k) { return v(a.x*k, a.y*k, a.z*k); }
static float dot(V a, V b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
static float len(V a) { return sqrtf(dot(a,a)); }
static V norm(V a) { return mul(a, 1/(len(a)+1e-9f)); }
static float cl(float x, float a, float b) { return x<a?a:x>b?b:x; }
static float mix(float a, float b, float t) { return a+(b-a)*t; }
static float sst(float a, float b, float x) { x=cl((x-a)/(b-a),0,1); return x*x*(3-2*x); }
static float hash(int x, int y, int z) {
  unsigned h = x*374761393u + y*668265263u + z*2147483647u; h=(h^(h>>13))*1274126177u; return ((h^(h>>16))&0xffffff)/16777215.f; }
static float noise(V p) {
  int x=floorf(p.x),y=floorf(p.y),z=floorf(p.z); float a=p.x-x,b=p.y-y,c=p.z-z;
  a=a*a*(3-2*a); b=b*b*(3-2*b); c=c*c*(3-2*c);
  #define H(i,j,k) hash(x+i,y+j,z+k)
  return mix(mix(mix(H(0,0,0),H(1,0,0),a),mix(H(0,1,0),H(1,1,0),a),b),mix(mix(H(0,0,1),H(1,0,1),a),mix(H(0,1,1),H(1,1,1),a),b),c); }
static float fbm(V p, int n) { float s=0,a=.5; for(int i=0;i<n;i++){ s+=a*noise(p); p=mul(p,2.03f); p.x+=17; a*=.5; } return s; }
static float ridge(V p, int n) { float s=0,a=.55; for(int i=0;i<n;i++){ float t=1-fabsf(2*noise(p)-1); s+=a*t*t; p=mul(p,2.1f); p.y+=9; a*=.5; } return s; }

enum { ROCK, WOOD, BARK, THATCH, DARK, WATER, RED, CREAM, OCHRE, BLUE, SAIL, STONE, CLAY, GOLD, BAMBOO, ROPE, IRON, EMBER, NIPA, SAWALI, BLADE, LEAF, MATS };
static float best; static int bestm;
#pragma omp threadprivate(best, bestm)
static void put(float d, int m) { if (d<best) { best=d; bestm=m; } }
static float box(V p, V c, V h) { p=sub(p,c); V q=v(fabsf(p.x)-h.x,fabsf(p.y)-h.y,fabsf(p.z)-h.z);
  return len(v(fmaxf(q.x,0),fmaxf(q.y,0),fmaxf(q.z,0)))+fminf(fmaxf(q.x,fmaxf(q.y,q.z)),0); }
static float cap(V p, V a, V b, float r) { V pa=sub(p,a),ba=sub(b,a); float h=cl(dot(pa,ba)/dot(ba,ba),0,1); return len(sub(pa,mul(ba,h)))-r; }
/* upright pointed log */
static float log_(V p, float x, float y, float h, float r) { p.x-=x; p.y-=y; float d=sqrtf(p.x*p.x+p.y*p.y);
  float rr = p.z>h-.35f ? r*cl((h-p.z)/.35f,0,1) : r; return fmaxf((d-rr)*.7f, fmaxf(-p.z,p.z-h)); }
/* gabled roof: ridge along x (dir 0) or y (dir 1); c = middle of the eaves */
static float roof(V p, V c, float half, float run, float rise, int dir) { p=sub(p,c); if(dir){float t=p.x;p.x=p.y;p.y=t;}
  float s=rise/run, d=(p.z-(rise-fabsf(p.y)*s))/sqrtf(1+s*s); d=fabsf(d+.10f)-.10f; return fmaxf(d, fmaxf(fabsf(p.x)-half, -p.z-.05f)); }
/* pyramid roof */
static float pyr(V p, V c, float run, float rise) { p=sub(p,c); float s=rise/run; float m=fmaxf(fabsf(p.x),fabsf(p.y));
  return fmaxf((p.z-(rise-m*s))/sqrtf(1+s*s), -p.z); }

static int kind, frame; static float N; static float LX,LY; 
/* A cluster of faceted crags. Outside its base the height is far below ground. */
static float peak(V p, float c, float R, float H, int seed) {
  float dx=p.x-c, dy=p.y-c, r=fmaxf(sqrtf(dx*dx+dy*dy),.9f*fmaxf(fabsf(dx),fabsf(dy)))/R;
  float edge=1.0f+.16f*(noise(v(p.x*.9f+seed,p.y*.9f,7))-.6f); if(r>edge) return -9;
  float wx=.35f*(noise(v(p.x*.8f,p.y*.8f,seed))-.5f), wy=.35f*(noise(v(p.x*.8f,p.y*.8f,seed+40))-.5f);
  float h=0; int n=R>3.6f?20:R>2?12:7;
  for(int i=0;i<n;i++){ float a=i*2.4f+seed, q=i?sqrtf((i+.3f)/n)*.74f:.0f; float cx=c+cosf(a)*q*R-.12f*R*(i==0), cy=c+sinf(a)*q*R-.12f*R*(i==0);
    float top=H*(i?(.5f+.5f*hash(i,seed,1))*(1.12f-1.05f*q):1), slope=H/R*(1.55f+.8f*hash(i,seed,2)); float X=p.x-cx+wx,Y=p.y-cy+wy,m=-9;
    int sides=5+(i&1); for(int k=0;k<sides;k++){ float t=6.2832f*(k+.5f*hash(i,k,seed))/sides; float tilt=.65f+.8f*hash(k,i,seed+3); m=fmaxf(m,(X*cosf(t)+Y*sinf(t))*tilt);} 
    float b=.16f*(1+hash(i,seed,9))*fminf(1,R/3); h=fmaxf(h,top-(sqrtf(fmaxf(m,0)*fmaxf(m,0)+b*b*4)-b*1.2f)*slope); }
  float drop=cl((edge-r)*R/.55f,0,1); h=fminf(h,H*1.05f)*powf(drop,.55f);
  float g=ridge(v(p.x*1.25f+seed,p.y*1.25f,h*.35f),4)-.42f; h+=g*.55f*drop*fminf(1,H/5);
  float k=.9f,f=h*k,st=floorf(f)+powf(f-floorf(f),2.4f); h=mix(h,st/k,.22f);
  return fmaxf(h,.03f); }
static void boat(V p, float cx, float cy, int dir, float L, int sail) {
  p.x-=cx; p.y-=cy; if(dir){float t=p.x;p.x=p.y;p.y=t;}
  float u=p.x/L, up=.35f+1.15f*u*u*u*u+.25f*u*u, w=.52f*sqrtf(cl(1-u*u,0,1))+.015f;
  float hull=fmaxf(fabsf(p.y)-w*cl((p.z+.25f)/.6f,.25f,1), fmaxf(-p.z-.1f,p.z-up)); hull=fmaxf(hull,fabsf(p.x)-L);
  float hole=fmaxf(fabsf(p.y)-w+.13f, fmaxf(.22f+.2f*u*u-p.z, fabsf(p.x)-L*.86f)); put(fmaxf(hull,-hole)*.5f,WOOD);
  for(int s=-1;s<=1;s+=2){ put(cap(p,v(-L*.62f,s*1.35f,.06f),v(L*.62f,s*1.35f,.06f),.07f),BAMBOO);
    for(int k=-1;k<=1;k++) put(cap(p,v(k*L*.4f,0,.52f),v(k*L*.4f,s*1.35f,.1f),.045f),BAMBOO); }
  for(int k=-2;k<=2;k++) put(box(p,v(k*L*.27f,0,.36f),v(.09f,.42f,.03f)),WOOD);
  if(sail){ put(cap(p,v(0,0,.2f),v(0,0,4.3f),.06f),BARK);
    float z=cl((p.z-1.1f)/2.9f,0,1), belly=.45f*sinf(3.14f*z); float hw=mix(1.35f,.95f,z);
    put(fmaxf(fmaxf(fabsf(p.y-.12f-belly)-.03f, fabsf(p.x)-hw), fabsf(p.z-2.55f)-1.45f)*.7f, SAIL);
    put(cap(p,v(-1.45f,.12f,1.08f),v(1.45f,.12f,1.08f),.05f),BAMBOO); put(cap(p,v(-1.05f,.12f,4.0f),v(1.05f,.12f,4.0f),.05f),BAMBOO); }
  else if(sail==0){ float r=sqrtf(p.y*p.y+(p.z-.45f)*(p.z-.45f)); put(fmaxf(fabsf(r-.55f)-.03f,fmaxf(fabsf(p.x)-L*.3f,.5f-p.z)),THATCH);} }
static void wall_logs(V p, int along_y) { for(int i=0;i<4;i++){ float t=-.375f+.25f*i; float h=2.05f+.22f*hash(i,kind,5);
    put(log_(p, along_y?0:t, along_y?t:0, h,.135f), BARK);} 
  for(int k=0;k<2;k++){ float z=.65f+.95f*k; put(along_y?cap(p,v(.13f,-.5f,z),v(.13f,.5f,z),.05f):cap(p,v(-.5f,.13f,z),v(.5f,.13f,z),.05f),ROPE);} }
static void legs(V p, float c, float w, float h, float r) { for(int i=0;i<4;i++){ float sx=i&1?1:-1, sy=i&2?1:-1; put(cap(p,v(c+sx*w,c+sy*w,0),v(c+sx*w*.86f,c+sy*w*.86f,h),r),BARK);} 
  for(int k=0;k<(int)(h/1.5f);k++){ float z=.4f+1.5f*k,z2=z+1.2f; float a=w*mix(1,.86f,z/h),b=w*mix(1,.86f,z2/h);
   put(cap(p,v(c+a,c-a,z),v(c+b,c+b,z2),r*.45f),BAMBOO); put(cap(p,v(c-a,c+a,z),v(c+b,c+b,z2),r*.45f),BAMBOO); 
   put(cap(p,v(c+a,c+a,z),v(c+b,c-b,z2),r*.45f),BAMBOO); put(cap(p,v(c+a,c+a,z),v(c-b,c+b,z2),r*.45f),BAMBOO);} }
static void rail(V p, float c, float w, float z) { for(int k=0;k<2;k++){ float y=z+.32f+.32f*k; 
   put(cap(p,v(c-w,c+w,y),v(c+w,c+w,y),.045f),BAMBOO); put(cap(p,v(c+w,c-w,y),v(c+w,c+w,y),.045f),BAMBOO); put(cap(p,v(c-w,c-w,y),v(c+w,c-w,y),.045f),BAMBOO); put(cap(p,v(c-w,c-w,y),v(c-w,c+w,y),.045f),BAMBOO);} }

#define GN 900
static float GH[GN][GN], GB[GN][GN], gscale, gorg;
static float grid(float (*g)[GN], float x, float y) { x=(x-gorg)*gscale; y=(y-gorg)*gscale; int i=x, j=y;
  if(x<0||y<0||i>=GN-1||j>=GN-1) return -9; float a=x-i,b=y-j; float q=g[j][i],r=g[j][i+1],s=g[j+1][i],t=g[j+1][i+1];
  if(fminf(fminf(q,r),fminf(s,t))<-5) return a<.5f?(b<.5f?q:s):(b<.5f?r:t); return mix(mix(q,r,a),mix(s,t,a),b); }
static float ground_height(V p) { float c=(N-1)/2; 
  if(kind<3){ float H[3]={11.5f,8.8f,6.f}; return peak(p,c,N/2+.35f,H[kind],kind+1); }
  if(kind<5) return peak(p,c,N/2+.3f,kind==3?3.5f:2.5f,kind+4);
  if(kind==5) { float h=peak(p,c,N/2+.35f,8.6f,11); float gx=fabsf(p.x-c+.3f), gy=p.y-(N-1.9f); if(gy>0&&gx<1.7f) h=h<-5?h:fminf(h,.03f+5*sst(1.15f,1.7f,gx)); return h; }
  /* a spring breaking out of the rock halfway up and falling to the front */
  float back=c-.1f, pk=peak(p,c-.35f,N/2+.25f,7.4f,24), ch=fabsf(p.x-c)-.85f, front=N-1.75f;
  float lip=3.5f+.25f*noise(v(p.x*3,2,5)), bed=p.y<front?lip-.25f*(p.y-back)/(front-back):lip*cl(1-(p.y-front)/.55f,0,1)-.25f;
  if(ch<.35f&&p.y>back&&p.y<N-.5f){ float side=fmaxf(pk,fmaxf(.02f,bed)+.5f); return mix(side,fmaxf(bed,.16f),sst(.3f,-.05f,ch)); } return pk; }
static void build_grid(void) { gorg=-2; gscale=(GN-1)/(N+3); 
  #pragma omp parallel for schedule(dynamic,8)
  for(int j=0;j<GN;j++) for(int i=0;i<GN;i++) { float h=ground_height(v(gorg+i/gscale,gorg+j/gscale,0)); GH[j][i]=h<.14f?-9:h; }
  int R=(int)(.8f*gscale); static float T[GN][GN];
  #pragma omp parallel for
  for(int j=0;j<GN;j++) for(int i=0;i<GN;i++){ float a=0;int n=0; for(int k=-R;k<=R;k+=3){int q=i+k; if(q>=0&&q<GN){a+=fmaxf(GH[j][q],0);n++;}} T[j][i]=a/n; }
  #pragma omp parallel for
  for(int j=0;j<GN;j++) for(int i=0;i<GN;i++){ float a=0;int n=0; for(int k=-R;k<=R;k+=3){int q=j+k; if(q>=0&&q<GN){a+=T[q][i];n++;}} GB[j][i]=a/n; } }
#define HF fminf((p.z-grid(GH,p.x,p.y))*.2f,.14f)
static int turn;
/* ---- houses ------------------------------------------------------------ */
static float hipd;  /* which way the straw runs: 1 on the hipped ends */
/* A nipa roof: steep sides, hipped ends with a small gable above them, laid in
   courses. Its ridge runs along y. */
static float nipa(V p, V c, float hx, float hy, float rise, float gable) {
  p=sub(p,c); float ax=fabsf(p.x), ay=fabsf(p.y), s=rise/hx, s2=rise*.80f/(hy-gable);
  float side=rise-ax*s, end=(hy-ay)*s2; if(ay<gable+.02f) end=99;
  hipd=end<side; float h=fminf(side,end), sl=hipd?s2:s, len_=sqrtf(1+sl*sl);
  float down=(rise-h)*len_/sl, course=fmodf(down+9,.46f)/.46f;
  float along=hipd?p.x:p.y; float fr=.05f*noise(v(along*9,down*1.2f,3))+.05f*noise(v(along*23,7,down*2));
  float top=(p.z-h)/len_-.085f*course-fr*(.4f+course*.6f), d=fmaxf(top,-top-.30f);
  /* the lowest straw hangs down in a ragged fringe */
  float low=-.03f-.15f*noise(v(along*8,2,5)); return fmaxf(d,low-p.z)*.62f; }
static void post(V p, float x, float y, float z0, float z1, float r) { put(cap(p,v(x,y,z0),v(x,y,z1),r),BAMBOO); put(box(p,v(x,y,.07f),v(r*1.7f,r*1.7f,.09f)),STONE); }
static void tufts(V p, float half, int seed, int count) { /* grass at the foot of the walls */
  float c=2; for(int i=0;i<count;i++){ float t=hash(i,seed,1)*2-1, o=half+.12f+.35f*hash(i,seed,2); int side=i%4; if(side==0&&fabsf(t*half)<.8f) continue;
    float x=side==0?o:side==1?t*half:side==2?-o:t*half, y=side==0?t*half:side==1?o:side==2?t*half:-o; V q=sub(p,v(c+x,c+y,0));
    if(len(q)>.75f){ put(len(q)-.45f,BLADE); continue; }
    for(int k=0;k<6;k++){ float a=k*1.05f+i, l=.10f+.12f*hash(i,k,seed); put(cap(q,v(.04f*cosf(a),.04f*sinf(a),0),v(l*cosf(a),l*sinf(a),.2f+.2f*hash(k,i,4)),.018f),BLADE);} } }
/* A window with bars and a shutter propped open. Wall faces +x (dir 0) or +y. */
static void window_(V p, float face, float at, float z, float w, int dir) { if(dir){float t=p.x;p.x=p.y;p.y=t;} V q=sub(p,v(face,at,z)); if(len(q)>1.6f) return;
  put(box(q,v(0,0,0),v(.05f,w,.36f)),DARK); for(int k=-1;k<=1;k++) put(cap(q,v(.06f,k*w*.5f,-.36f),v(.06f,k*w*.5f,.36f),.026f),BAMBOO);
  put(cap(q,v(.06f,-w-.05f,-.39f),v(.06f,w+.05f,-.39f),.05f),BAMBOO); put(cap(q,v(.06f,-w-.05f,.39f),v(.06f,w+.05f,.39f),.05f),BAMBOO);
  put(cap(q,v(.06f,-w-.03f,-.39f),v(.06f,-w-.03f,.39f),.045f),BAMBOO); put(cap(q,v(.06f,w+.03f,-.39f),v(.06f,w+.03f,.39f),.045f),BAMBOO);
  { V u=sub(q,v(.08f,0,.40f)); float a=.62f, X=u.x*cosf(a)-u.z*sinf(a), Z=u.x*sinf(a)+u.z*cosf(a); (void)Z; put(box(v(X,u.y,Z),v(.36f,0,0),v(.36f,w+.04f,.03f)),SAWALI); }
  put(cap(q,v(.07f,w*.7f,-.34f),v(.62f,w*.7f,-.02f),.022f),BAMBOO); }
static void kubo(V p, int look) {
  float c=2, w=look==3?2.12f:1.95f, fl=look==3?.62f:look==1?1.15f:.92f, wh=look==1?2.35f:2.45f, top=fl+wh, X=c+w;
  float near=box(p,v(c,c,3),v(w+1.3f,w+1.3f,3.2f)); if(near>.6f){ put(near-.3f,NIPA); return; }
  /* raised floor on posts */
  for(int i=0;i<3;i++) for(int j=0;j<3;j++) if(i!=1||j!=1) post(p,c+(i-1)*w,c+(j-1)*w,0,i==1||j==1?fl+.1f:top+.1f,i==1||j==1?.085f:.105f);
  put(box(p,v(c,c,fl),v(w+.06f,w+.06f,.07f)),BAMBOO);
  /* walls: woven bamboo, or boards */
  { float sh=box(p,v(c,c,fl+wh/2),v(w,w,wh/2)), in=box(p,v(c,c,fl+wh/2),v(w-.1f,w-.1f,wh/2+.2f)); float door=box(p,v(X,c,fl+.98f),v(.4f,.50f,.93f)); put(fmaxf(fmaxf(sh,-in),-door),look==2||look==3?WOOD:SAWALI);
    put(box(p,v(X-.28f,c,fl+.98f),v(.12f,.52f,.95f)),DARK); }
  for(int k=0;k<3;k++){ float z=fl+.10f+(wh-.16f)*k/2; for(int s=-1;s<=1;s+=2){ if(k!=1){ put(cap(p,v(X+.03f,c-w,z),v(X+.03f,c+w,z),.055f),BAMBOO); } else put(cap(p,v(X+.03f,c+s*w,z),v(X+.03f,c+s*.55f,z),.045f),BAMBOO); } put(cap(p,v(c-w,c+w+.03f,z),v(c+w,c+w+.03f,z),k==1?.045f:.055f),BAMBOO); }
  /* door frame, and the door swung in */
  for(int s=-1;s<=1;s+=2) put(cap(p,v(X+.03f,c+s*.54f,fl),v(X+.03f,c+s*.54f,fl+1.98f),.06f),BARK); put(cap(p,v(X+.03f,c-.6f,fl+1.98f),v(X+.03f,c+.6f,fl+1.98f),.07f),BARK);
  put(box(p,v(X-.13f,c-.30f,fl+.98f),v(.03f,.22f,.9f)),WOOD);
  window_(p,X,c+1.24f,fl+1.22f,.36f,0); if(look!=1) window_(p,X,c-1.24f,fl+1.22f,.36f,0);
  window_(p,c+w,c-(look==2?.0f:.95f),fl+1.22f,look==2?.62f:.44f,1); if(look!=2) window_(p,c+w,c+.95f,fl+1.22f,.44f,1);
  /* steps */
  { int n=look==3?2:3; for(int s=-1;s<=1;s+=2) put(cap(p,v(X+.86f,c+s*.42f,.0f),v(X+.02f,c+s*.42f,fl+.02f),.05f),BAMBOO); for(int k=1;k<=n;k++){ float t=(k-.2f)/(n+.4f); put(cap(p,v(X+.86f-.84f*t,c-.48f,fl*t),v(X+.86f-.84f*t,c+.48f,fl*t),.055f),BAMBOO);} }
  /* gable wall below the roof, and rafters showing under the eaves */
  { float rise=look==1?3.0f:look==3?2.75f:2.6f, hx=w+.50f, hy=w+.46f, gb=look==2?.65f:look==1?.35f:.95f, z=top-.22f;
    put(nipa(p,v(c,c,z),hx,hy,rise,gb),NIPA);
    put(cap(p,v(c,c-gb-.18f,z+rise+.10f),v(c,c+gb+.18f,z+rise+.10f),.13f),NIPA);
    for(int s=-1;s<=1;s+=2) for(int e=-1;e<=1;e+=2) put(cap(p,v(c-s*.30f,c+e*(gb+.12f),z+rise+.42f),v(c+s*.34f,c+e*(gb+.12f),z+rise-.22f),.045f),BAMBOO);
    for(int k=-3;k<=3;k++) put(cap(p,v(X-.05f,c+k*.62f,top+.02f),v(X+.55f,c+k*.62f,top-.42f),.035f),BAMBOO); }
  /* what people keep about the house */
  if(look==0){ V q=sub(p,v(c+1.3f,X+.38f,0)); float r=len(v(q.x,q.y,0)); put(fmaxf((r-.24f*sqrtf(cl(1-powf((q.z-.32f)/.38f,2),0,1))-.03f)*.6f,fmaxf(q.z-.66f,-q.z)),CLAY); put(fmaxf(fabsf(r-.13f)-.03f,fabsf(q.z-.68f)-.04f),CLAY); }
  if(look==1){ for(int k=0;k<5;k++) put(cap(p,v(c-1.5f+.0f*k,X+.25f+.16f*(k%3),.10f+.17f*(k/3)),v(c-.3f,X+.25f+.16f*(k%3),.10f+.17f*(k/3)),.085f),BARK); }
  if(look==2){ for(int k=0;k<2;k++){ V q=sub(p,v(c-1.1f+.7f*k,X+.36f,.25f)); q.z*=.8f; put(len(q)-.27f-.02f*noise(mul(p,8)),SAIL);} }
  if(look==3){ /* the hero's: a lantern by the door, a flower pot and a bench */
    put(cap(p,v(X+.03f,c-.72f,fl+1.75f),v(X+.36f,c-.72f,fl+1.78f),.03f),IRON); { V q=sub(p,v(X+.34f,c-.72f,fl+1.5f)); put(len(v(q.x,q.y,q.z*.7f))-.085f,EMBER); put(box(q,v(0,0,.16f),v(.11f,.11f,.025f)),IRON); put(box(q,v(0,0,-.15f),v(.11f,.11f,.025f)),IRON); }
    put(box(p,v(c+.2f,X+.42f,.42f),v(.7f,.2f,.05f)),WOOD); for(int s=-1;s<=1;s+=2) put(box(p,v(c+.2f+s*.55f,X+.42f,.2f),v(.05f,.15f,.2f)),BARK);
    V q=sub(p,v(X+.45f,c+1.55f,0)); float r=len(v(q.x,q.y,0)); put(fmaxf(r-(.15f+.13f*cl(q.z/.36f,0,1)),fmaxf(q.z-.36f,-q.z)),CLAY); for(int i=0;i<8;i++){ float a=i*2.4f,o=.06f+.19f*hash(i,3,1),h=.5f+.24f*hash(i,5,2); V e=v(o*cosf(a),o*sinf(a),h); put(cap(q,v(0,0,.34f),e,.02f),BLADE); put(len(sub(q,e))-.075f,i%3?RED:OCHRE);} }
  tufts(p,w,look+3,34); }
/* A boulder: a few blocks, each cut by random planes. */
static float block_(V p, V c, float R, int seed) { p=sub(p,c); float d=-9; for(int i=0;i<13;i++){ float z=1-2*(i+.5f)/13, a=i*2.4f+seed, r=sqrtf(1-z*z); V n=norm(v(r*cosf(a)+.25f*hash(i,seed,1),r*sinf(a)+.25f*hash(i,seed,2),z*.9f)); d=fmaxf(d,dot(p,n)-R*(.72f+.34f*hash(i,seed,3))); } return d; }
static void boulder(V p, int look) { float o=.05f*(ridge(mul(p,4.2f),3)-.4f);
  put((block_(p,v(-.06f,-.08f,.26f),look?.52f:.46f,look*7+3)-o)*.7f,ROCK); put((block_(p,v(.34f,.16f,.10f),.26f,look*5+11)-o)*.7f,ROCK); put((block_(p,v(-.12f,.42f,.06f),.17f,look*3+23)-o)*.7f,ROCK); if(look) put((block_(p,v(-.42f,.14f,.12f),.22f,31)-o)*.7f,ROCK);
  for(int i=0;i<9;i++){ float a=i*.7f+look; V q=sub(p,v(.55f*cosf(a),.55f*sinf(a),0)); for(int k=0;k<4;k++) put(cap(q,v(0,0,0),v(.09f*cosf(k*1.6f+i),.09f*sinf(k*1.6f+i),.13f+.12f*hash(i,k,look)),.016f),BLADE);} }
/* A broad old tree: roots, forking limbs, and leaves in heavy clumps. */
static void tree_(V p, int look) {
  float lean=look==1?-.35f:look==2?.45f:look==3?-.6f:look==4?.25f:.12f, H=look==2?2.4f:look==3?2.6f:look==4?3.5f:2.9f; V a=v(0,0,0), b=v(lean*.5f,-lean*.35f,H*.55f), t=v(lean,-lean*.8f,H);
  float bark=.035f*ridge(v(p.x*5,p.y*5,p.z*1.1f),2);
  { float r=.24f+.16f*cl(1-p.z/.8f,0,1)*cl(1-p.z/.8f,0,1); put((cap(p,a,b,r)-bark)*.8f,BARK); put((cap(p,b,t,.19f)-bark)*.8f,BARK); }
  for(int i=0;i<6;i++){ float q=i*1.05f+look, l=.55f+.3f*hash(i,look,1); put((cap(p,v(.12f*cosf(q),.12f*sinf(q),.3f),v(l*cosf(q),l*sinf(q),-.02f),.085f)-bark)*.8f,BARK); }
  int n=look==2?9:look==3?8:look==4?13:11; float leafy=1e9f; for(int i=0;i<n;i++){ float q=i*2.4f+look*1.3f, o=i?.55f+.95f*sqrtf((float)i/n):0, z=H+.75f+(i?(.75f-.95f*(float)i/n)+.35f*hash(i,look,7):.95f); V e=v(t.x+o*cosf(q),t.y+o*sinf(q),z);
    if(i%2) put(cap(p,t,v(mix(t.x,e.x,.8f),mix(t.y,e.y,.8f),e.z-.35f),.07f),BARK);
    V u=sub(p,e); u.z*=1.35f; leafy=fminf(leafy,len(u)-(.62f+.24f*hash(i,look,9))); }
  if(leafy<.35f) leafy+=.30f*(fbm(mul(p,3.1f),2)-.38f)+.26f*(noise(mul(p,8.5f))-.42f)+.12f*(noise(mul(p,17))-.5f);
  put(leafy*.55f,LEAF); }
static float map(V p) {
  best=1e9; float c=(N-1)/2;
  /* quarter turns, for things the player can place facing any way */
  for(int i=0;i<turn;i++) p=v(p.y,2*c-p.x,p.z);
  switch(kind) {
  case 0: case 1: case 2: case 3: case 4: put(HF,ROCK); break;
  case 5: { float x=c-.3f, gy=N-1.9f; float hole=cap(p,v(x,c,.5f),v(x,gy+2,.5f),1.05f); put(fmaxf(HF,-hole*.8f),ROCK); if(p.y<gy-.25f) put(hole<0?.02f:.05f+hole,DARK);
     for(int s=-1;s<=1;s+=2) put(cap(p,v(x+s*1.12f,gy+.1f,0),v(x+s*1.0f,gy+.1f,1.75f),.12f),BARK); put(cap(p,v(x-1.4f,gy+.1f,1.8f),v(x+1.4f,gy+.1f,1.8f),.13f),BARK); } break;
  case 6: { put(HF,ROCK); float ch=fabsf(p.x-c)-.95f; ch+=.1f; if(ch<.05f&&p.y>c-.1f&&p.y<N-.5f){ float w=grid(GH,p.x,p.y)+.12f; put(fmaxf(fminf((p.z-w)*.2f,.14f),ch),WATER);} } break;
  case 7: wall_logs(p,0); break;
  case 8: wall_logs(p,1); break;
  case 9: put(log_(p,0,0,3.5f,.24f),BARK); for(int k=0;k<4;k++) put(fmaxf(fabsf(len(v(p.x,p.y,0))-.25f)-.05f,fabsf(p.z-.8f-k*.6f)-.05f),k&1?RED:CREAM);
     put(box(p,v(.02f,.27f,2.15f),v(.2f,.02f,.7f)),RED); put(box(p,v(.02f,.285f,2.4f),v(.13f,.02f,.13f)),CREAM); break;
  case 10: { legs(p,c,1.05f,3.6f,.12f); put(box(p,v(c,c,3.6f),v(1.2f,1.2f,.08f)),WOOD); rail(p,c,1.12f,3.65f); 
     for(int i=0;i<4;i++) put(cap(p,v(c+(i&1?1:-1)*1.0f,c+(i&2?1:-1)*1.0f,3.6f),v(c+(i&1?1:-1)*1.0f,c+(i&2?1:-1)*1.0f,5.2f),.07f),BARK); put(pyr(p,v(c,c,5.0f),1.65f,1.5f)*.8f,THATCH); } break;
  case 11: { legs(p,c,1.55f,8.6f,.15f); for(int f=0;f<3;f++){ float z=3.2f+f*2.7f,w=1.62f-.1f*f; put(box(p,v(c,c,z),v(w,w,.09f)),WOOD); rail(p,c,w-.06f,z);} 
     put(box(p,v(c,c,9.2f),v(1.0f,1.0f,.65f)),WOOD); put(pyr(p,v(c,c,9.8f),2.05f,2.3f)*.8f,THATCH); put(cap(p,v(c,c,12),v(c,c,13.1f),.05f),BARK); put(box(p,v(c+.42f,c,12.7f),v(.4f,.02f,.24f)),RED);
     put(cap(p,v(c+2.0f,c+1.2f,0),v(c+1.55f,c+1.2f,3.2f),.05f),BAMBOO); put(cap(p,v(c+2.0f,c+.75f,0),v(c+1.55f,c+.75f,3.2f),.05f),BAMBOO); for(int k=1;k<9;k++){float t=k/9.f; put(cap(p,v(c+2.0f-.45f*t,c+.75f,3.2f*t),v(c+2.0f-.45f*t,c+1.2f,3.2f*t),.03f),BAMBOO);} } break;
  case 12: { legs(p,c,1.15f,1.5f,.15f); for(int i=0;i<4;i++){float sx=i&1?1:-1,sy=i&2?1:-1; V q=sub(p,v(c+sx*1.05f,c+sy*1.05f,1.25f)); put(fmaxf(sqrtf(q.x*q.x+q.y*q.y)-.34f,fabsf(q.z)-.06f),WOOD);} 
     put(box(p,v(c,c,2.35f),v(1.3f,1.3f,.85f)),BAMBOO); put(box(p,v(c,c+1.31f,2.3f),v(.32f,.03f,.55f)),DARK); put(pyr(p,v(c,c,3.0f),2.05f,3.1f)*.8f,THATCH); } break;
  case 13: case 14: { float w=.95f; for(int i=0;i<4;i++){float sx=i&1?1:-1,sy=i&2?1:-1; put(cap(p,v(c+sx*w,c+sy*w,0),v(c+sx*w,c+sy*w,1.75f+(sy<0?.55f:0)),.06f),BAMBOO);} 
     float zz=2.05f-.29f*(p.y-c)-.12f*cosf((p.x-c)*3.3f); put(fmaxf(fabsf(p.z-zz)-.035f,fmaxf(fabsf(p.x-c)-1.15f,fabsf(p.y-c)-1.2f))*.7f,kind==13?RED:BLUE);
     put(box(p,v(c,c+.35f,.55f),v(.85f,.42f,.06f)),WOOD); put(box(p,v(c,c+.35f,.27f),v(.75f,.34f,.27f)),WOOD);
     for(int i=0;i<7;i++){ V q=v(c-.7f+.23f*i,c+.22f+.25f*(i%2),.7f); put(len(sub(p,q))-.12f,i%3==0?OCHRE:i%3==1?RED:CLAY);} } break;
  case 15: boat(p,c,c,0,3.1f,1); break;
  case 16: boat(p,c,c,1,3.1f,1); break;
  case 17: boat(p,c,c,0,1.75f,0); break;
  case 18: boat(p,c,c,1,1.75f,0); break;
  case 19: { float h=2.6f*(.5f+.5f*noise(v(2.1f,p.x*2.5f+3,p.y*2.5f))); put(box(p,v(0,0,h/2),v(.46f,.46f,h/2))-.03f*noise(mul(p,6)),STONE);} break;
  case 20: { for(int s=-1;s<=1;s+=2){ put(box(p,v(c+s*1.05f,c,1.6f),v(.42f,.42f,1.6f)),STONE); put(box(p,v(c+s*1.05f,c,3.2f),v(.52f,.52f,.13f)),STONE);} put(box(p,v(c-.25f,c,3.65f),v(1.35f,.42f,.32f)),STONE);
     put(box(p,v(c+.2f,c+1.1f,.2f),v(.5f,.3f,.2f)),STONE); put(box(p,v(c-1.1f,c-1.0f,.55f),v(.35f,.35f,.55f)),STONE);} break;
  case 21: { float z=p.z; float r=z<.12f?.2f:.42f*sqrtf(cl(1-powf((z-.55f)/.62f,2),0,1)); r=fmaxf(r,z>1.0f&&z<1.2f?.24f:.16f); put(fmaxf((len(v(p.x,p.y,0))-r)*.6f,fmaxf(z-1.22f,-z)),CLAY);
     put(cap(p,v(0,0,1.25f),v(0,0,1.3f),.2f),CLAY); put(len(sub(p,v(0,0,1.55f)))-.1f,CLAY);} break;
  case 22: { put(box(p,v(0,0,.18f),v(.36f,.36f,.18f)),WOOD); put(cap(p,v(0,0,.5f),v(0,0,1.15f),.24f),WOOD); put(len(sub(p,v(0,0,1.68f)))-.27f,WOOD);
     for(int s=-1;s<=1;s+=2){ put(cap(p,v(s*.24f,.02f,1.2f),v(s*.33f,.2f,.85f),.08f),WOOD); put(cap(p,v(s*.33f,.2f,.85f),v(0,.3f,.8f),.08f),WOOD); put(cap(p,v(s*.17f,.1f,.4f),v(s*.26f,.34f,.78f),.1f),WOOD); put(cap(p,v(s*.26f,.34f,.78f),v(s*.2f,.36f,.35f),.09f),WOOD);
       put(len(sub(p,v(s*.1f,.23f,1.72f)))-.05f,CREAM);} put(fmaxf(len(v(p.x,p.y,0))-.29f,fabsf(p.z-1.86f)-.05f),RED);} break;
  case 23: { put(cap(p,v(0,0,0),v(0,0,1.7f),.07f),BARK); put(fmaxf(len(v(p.x,p.y,0))-.05f-.1f*(p.z-1.5f),fabsf(p.z-1.75f)-.2f),CLAY); V q=sub(p,v(0,0,2.1f)); q.z*=.55f; put(len(q)-.13f,GOLD);} break;
  case 24: { put(box(p,v(c,c,.9f),v(1.35f,2.0f,.06f)),WOOD); for(int i=0;i<4;i++) put(cap(p,v(c+(i&1?1.2f:-1.2f),c+(i&2?1.8f:-1.8f),0),v(c+(i&1?1.2f:-1.2f),c+(i&2?1.8f:-1.8f),2.4f),.08f),BARK);
     put(roof(p,v(c,c,2.35f),2.35f,1.85f,1.35f,1)*.8f,THATCH); for(int i=0;i<3;i++) put(cap(p,v(c-.8f+.8f*i,c-1.2f,1.1f),v(c-.8f+.8f*i,c+1.2f,1.1f),.13f),i==1?OCHRE:CREAM);} break;
  case 25: case 26: case 27: /* a low split-rail fence: along x, along y, and a corner */
    put(log_(p,0,0,1.15f,.10f),BARK);
    for(int k=0;k<2;k++){ float z=.42f+.42f*k, s=.05f*(k?1:-1);
      if(kind!=26) put(cap(p,v(kind==27?0:-.52f,s,z+.03f),v(.52f,-s,z-.03f),.062f),WOOD);
      if(kind!=25) put(cap(p,v(s,kind==27?0:-.52f,z-.03f),v(-s,.52f,z+.03f),.062f),WOOD); } break;
  case 28: { put(cap(p,v(0,0,0),v(0,0,2.35f),.07f),BARK); put(cap(p,v(.62f,-.62f,1.62f),v(-.62f,.62f,1.70f),.055f),BARK);
    put(cap(p,v(0,0,.95f),v(0,0,1.55f),.23f+.03f*noise(mul(p,9))),SAIL); put(cap(p,v(.2f,-.2f,1.6f),v(.56f,-.56f,1.55f),.11f),SAIL); put(cap(p,v(-.2f,.2f,1.6f),v(-.56f,.56f,1.6f),.11f),SAIL);
    put(cap(p,v(.6f,-.6f,1.6f),v(.68f,-.68f,1.4f),.06f),THATCH); put(cap(p,v(-.6f,.6f,1.66f),v(-.68f,.68f,1.45f),.06f),THATCH); put(cap(p,v(0,0,.62f),v(0,0,.95f),.17f),THATCH);
    put(len(sub(p,v(0,0,2.0f)))-.21f,CREAM); { float r=len(v(p.x,p.y,0)); put(fmaxf((p.z-(2.62f-r*.72f))*.8f,fmaxf(r-.56f,2.13f-p.z)),THATCH);} } break;
  case 29: { put(cap(p,v(.34f,-.34f,0),v(.34f,-.34f,1.5f),.06f),BARK); put(cap(p,v(-.34f,.34f,0),v(-.34f,.34f,1.5f),.06f),BARK);
    V q=v((p.x-p.y)*.7071f,(p.x+p.y)*.7071f,p.z-1.12f); put(box(q,v(0,.02f,0),v(.66f,.05f,.30f)),WOOD);
    put(cap(q,v(-.05f,.09f,-.18f),v(-.05f,.09f,.06f),.03f),OCHRE); for(int s=-1;s<=1;s+=2) put(cap(q,v(-.05f,.09f,-.02f),v(-.05f+s*.17f,.09f,.17f),.05f),OCHRE); } break;
  /* ---- furniture for the rooms; long pieces run along y from tile 0 ---- */
  case 30: { put(box(p,v(0,.5f,.92f),v(.42f,.95f,.06f)),WOOD); for(int i=0;i<4;i++) put(box(p,v(i&1?.33f:-.33f,i&2?1.35f:-.35f,.45f),v(.06f,.06f,.45f)),BARK); put(box(p,v(0,.5f,.3f),v(.36f,.85f,.04f)),BARK);
    put(box(p,v(-.05f,.95f,1.03f),v(.10f,.46f,.03f)),BAMBOO); put(box(p,v(.12f,.9f,1.02f),v(.07f,.5f,.03f)),CREAM); put(cap(p,v(.15f,-.2f,1.02f),v(-.2f,.1f,1.02f),.035f),BAMBOO); put(box(p,v(.18f,-.22f,1.05f),v(.12f,.07f,.07f)),IRON);
    put(box(p,v(.42f,.05f,.86f),v(.09f,.16f,.12f)),IRON); put(box(p,v(-.2f,.35f,.45f),v(.18f,.3f,.1f)),WOOD); put(cap(p,v(-.28f,-.3f,1.0f),v(-.28f,-.3f,1.22f),.09f),CLAY); } break;
  case 31: { float r=len(v(p.x,p.y,0)); put(fmaxf(r-.36f,fmaxf(p.z-.5f,-p.z)),BARK); put(fmaxf(fabsf(r-.36f)-.02f,fabsf(p.z-.38f)-.04f),IRON);
    put(box(p,v(0,0,.56f),v(.22f,.3f,.06f)),IRON); put(box(p,v(0,0,.7f),v(.12f,.16f,.12f)),IRON); put(box(p,v(0,-.04f,.88f),v(.17f,.40f,.09f)),IRON);
    { V q=sub(p,v(0,.36f,.9f)); float t=cl(q.y/.42f,0,1); put((sqrtf(q.x*q.x+q.z*q.z)-.10f*(1-t*.85f))*.7f+fmaxf(0,fmaxf(-q.y,q.y-.42f)),IRON); }
    put(cap(p,v(.05f,-.25f,1.02f),v(.42f,.05f,1.02f),.03f),BAMBOO); put(box(p,v(.02f,-.28f,1.04f),v(.08f,.08f,.07f)),IRON); } break;
  case 32: { float body=box(p,v(.5f,.5f,.45f),v(.9f,.9f,.45f)), pit=box(p,v(.6f,.6f,.95f),v(.55f,.55f,.22f)); put(fmaxf(body,-pit),STONE); float mouth=box(p,v(1.45f,.5f,.28f),v(.3f,.32f,.2f)); (void)mouth;
    for(int i=0;i<9;i++){ V q=v(.25f+.35f*(i%3),.25f+.35f*(i/3),.78f+.05f*(i%2)); put(len(sub(p,q))-.17f,i%4==3?DARK:EMBER);} 
    put(box(p,v(-.1f,-.1f,1.5f),v(.32f,.32f,1.5f)),STONE); put(box(p,v(-.1f,-.1f,2.95f),v(.38f,.38f,.08f)),STONE); put(box(p,v(.1f,.1f,1.75f),v(.5f,.5f,.07f)),IRON);
    put(cap(p,v(1.2f,.0f,.98f),v(1.55f,-.35f,.98f),.03f),IRON); } break;
  case 33: { put(box(p,v(0,2,.44f),v(.34f,2.42f,.42f)),WOOD); put(box(p,v(0,2,.92f),v(.46f,2.5f,.06f)),BARK); for(int i=0;i<6;i++) put(box(p,v(.36f,-.35f+.94f*i,.44f),v(.03f,.05f,.42f)),BARK);
    put(cap(p,v(0,.2f,1.02f),v(0,.2f,1.16f),.17f),CLAY); put(cap(p,v(-.1f,.65f,1.0f),v(-.1f,.65f,1.2f),.11f),CREAM);
    put(box(p,v(0,3.7f,1.02f),v(.22f,.3f,.05f)),THATCH); for(int i=0;i<5;i++) put(len(sub(p,v(-.1f+.2f*(i%2),3.5f+.1f*i,1.14f)))-.10f,i%2?RED:OCHRE);
    put(cap(p,v(0,2.0f,.98f),v(0,2.0f,1.38f),.03f),IRON); put(cap(p,v(0,1.72f,1.36f),v(0,2.28f,1.36f),.025f),IRON); for(int s=-1;s<=1;s+=2){ put(fmaxf(len(sub(p,v(0,2+s*.28f,1.22f)))-.14f,p.z-1.16f),GOLD);} } break;
  case 34: { put(box(p,v(-.38f,.5f,1.1f),v(.05f,.95f,1.1f)),BARK); for(int s=-1;s<=1;s+=2) put(box(p,v(-.15f,.5f+s*.95f,1.1f),v(.26f,.05f,1.1f)),WOOD);
    for(int k=0;k<4;k++) put(box(p,v(-.15f,.5f,.1f+.62f*k),v(.27f,.95f,.04f)),WOOD);
    for(int k=0;k<3;k++) for(int i=0;i<5;i++){ float h=hash(i,k,7), y=-.27f+.385f*i, z=.16f+.62f*k; int mm[6]={CLAY,CREAM,OCHRE,RED,BLUE,THATCH}; int m=mm[(int)(h*5.99f)];
      if(h<.75f){ put(cap(p,v(-.13f,y,z+.10f),v(-.13f,y,z+.14f+.14f*h),.12f),m); } else put(box(p,v(-.13f,y,z+.13f),v(.12f,.14f,.13f)),m); } } break;
  case 35: { put(box(p,v(0,.5f,.86f),v(.42f,.95f,.05f)),WOOD); for(int i=0;i<4;i++) put(cap(p,v(i&1?.33f:-.33f,i&2?1.35f:-.35f,0),v(i&1?.28f:-.28f,i&2?1.25f:-.25f,.85f),.06f),BARK); put(box(p,v(0,.5f,.35f),v(.32f,.85f,.03f)),BARK);
    int mm[4]={RED,BLUE,EMBER,RED}; float yy[4]={-.2f,.18f,.98f,1.28f}, xx[4]={.12f,-.12f,-.14f,.14f}; for(int i=0;i<4;i++){ float r=i==1?.17f:.13f; put(len(sub(p,v(xx[i],yy[i],.9f+r)))-r,mm[i]); put(cap(p,v(xx[i],yy[i],.9f+r),v(xx[i],yy[i],1.0f+2.3f*r),.04f),CREAM);} 
    { V q=sub(p,v(.08f,.58f,1.04f)); put(fmaxf(fabsf(len(q)-.16f)-.03f,q.z-.02f),STONE); put(cap(q,v(0,0,0),v(.12f,.14f,.24f),.035f),STONE);} 
    for(int i=0;i<3;i++) put(cap(p,v(-.15f+.15f*i,.1f+.45f*i,.42f),v(-.15f+.15f*i,.1f+.45f*i,.56f),.12f),i%2?CLAY:CREAM); put(cap(p,v(-.25f,.62f,.9f),v(-.25f,.62f,1.12f),.04f),CREAM); put(len(sub(p,v(-.25f,.62f,1.2f)))-.05f,EMBER); } break;
  case 36: { for(int s=0;s<2;s++) for(int k=-1;k<=1;k+=2) put(cap(p,v(k*.36f,.0f+s*1.0f,0),v(k*-.10f,.0f+s*1.0f,.95f),.05f),BARK); put(cap(p,v(0,-.45f,.88f),v(0,1.45f,.88f),.17f),BARK); put(cap(p,v(0,1.44f,.88f),v(0,1.47f,.88f),.15f),CREAM);
    put(box(p,v(.02f,.55f,1.16f),v(.015f,.45f,.09f)),IRON); put(cap(p,v(.02f,1.0f,1.18f),v(.02f,1.14f,1.24f),.045f),WOOD); for(int i=0;i<4;i++) put(box(p,v(.55f,.5f+.05f*i,.05f+.09f*i),v(.13f,.75f,.035f)),BAMBOO); } break;
  case 37: { float o=box(p,v(0,0,.3f),v(.42f,.42f,.3f)), in=box(p,v(0,0,.5f),v(.36f,.36f,.42f)); put(fmaxf(o,-in),WOOD); for(int i=0;i<9;i++) put(len(sub(p,v(-.22f+.22f*(i%3),-.22f+.22f*(i/3),.5f+.07f*((i*5)%3))))-.14f,i%3==0?RED:i%3==1?OCHRE:THATCH);
    for(int k=0;k<2;k++) put(box(p,v(0,0,.18f+.28f*k),v(.45f,.45f,.03f)),fmaxf(fabsf(p.x),fabsf(p.y))>.4f?BARK:WOOD); } break;
  case 39: { /* a gate, swung open */ for(int s=-1;s<=1;s+=2) put(log_(p,s*.44f,0,1.5f,.11f),BARK); put(cap(p,v(-.52f,0,1.36f),v(.52f,0,1.40f),.05f),WOOD);
    for(int k=0;k<3;k++) put(cap(p,v(-.38f,.06f,.3f+.3f*k),v(-.30f,.86f,.3f+.3f*k),.045f),WOOD); put(cap(p,v(-.37f,.12f,.28f),v(-.31f,.82f,.92f),.04f),WOOD); put(cap(p,v(-.30f,.86f,.18f),v(-.30f,.86f,1.02f),.05f),BARK); } break;
  case 40: case 41: { float o=.02f*noise(mul(p,7)); float d=kind==40?box(p,v(0,0,.42f),v(.53f,.22f,.42f)):fminf(box(p,v(.16f,0,.42f),v(.38f,.22f,.42f)),box(p,v(0,.16f,.42f),v(.22f,.38f,.42f))); put(d-o,STONE);
    float t=kind==40?box(p,v(0,0,.9f),v(.53f,.27f,.07f)):fminf(box(p,v(.13f,0,.9f),v(.40f,.27f,.07f)),box(p,v(0,.13f,.9f),v(.27f,.40f,.07f))); put(t-o,STONE); } break;
  case 42: { float r=len(v(p.x,p.y,0)); put(fmaxf(r-(.2f+.16f*cl(p.z/.42f,0,1)),fmaxf(p.z-.42f,-p.z)),CLAY); put(fmaxf(fabsf(r-.36f)-.04f,fabsf(p.z-.43f)-.05f),CLAY);
    for(int i=0;i<9;i++){ float a=i*2.4f, q=.08f+.24f*hash(i,3,1), h=.62f+.36f*hash(i,5,2); V e=v(q*cosf(a),q*sinf(a),h); put(cap(p,v(0,0,.4f),e,.025f),THATCH); put(len(sub(p,e))-.10f,i%3==0?OCHRE:RED);} } break;
  case 43: { put(box(p,v(0,.5f,.84f),v(.46f,.98f,.05f)),WOOD); for(int i=0;i<4;i++) put(box(p,v(i&1?.36f:-.36f,i&2?1.36f:-.36f,.4f),v(.06f,.06f,.42f)),BARK); put(box(p,v(0,.5f,.24f),v(.04f,.85f,.04f)),BARK);
    put(cap(p,v(.05f,.2f,.9f),v(.05f,.2f,1.08f),.09f),CLAY); { V q=sub(p,v(-.08f,.95f,1.06f)); put(fmaxf(fabsf(len(q)-.2f)-.025f,q.z-.02f),CREAM); put(len(sub(q,v(0,0,-.05f)))-.13f,OCHRE);} } break;
  case 44: { put(cap(p,v(0,0,.03f),v(0,0,.05f),.24f),IRON); put(cap(p,v(0,0,0),v(0,0,1.75f),.035f),IRON); put(cap(p,v(0,0,1.75f),v(.26f,0,1.78f),.03f),IRON);
    V q=sub(p,v(.26f,0,1.42f)); put(box(q,v(0,0,.2f),v(.12f,.12f,.025f)),IRON); put(box(q,v(0,0,-.2f),v(.13f,.13f,.03f)),IRON); for(int i=0;i<4;i++) put(cap(q,v(i&1?.11f:-.11f,i&2?.11f:-.11f,-.2f),v(i&1?.11f:-.11f,i&2?.11f:-.11f,.2f),.016f),IRON); put(len(v(q.x,q.y,q.z*.6f))-.075f,EMBER); put(cap(q,v(0,0,.2f),v(0,0,.36f),.012f),IRON); } break;
  case 45: { float r=len(v(p.x,p.y,0)); put(fmaxf(r-.3f,fabsf(p.z-.56f)-.04f),WOOD); for(int i=0;i<4;i++){ float sx=i&1?1:-1,sy=i&2?1:-1; put(cap(p,v(sx*.24f,sy*.24f,0),v(sx*.14f,sy*.14f,.54f),.045f),BARK);} put(cap(p,v(-.2f,-.2f,.2f),v(.2f,-.2f,.2f),.025f),BARK); put(cap(p,v(-.2f,.2f,.2f),v(.2f,.2f,.2f),.025f),BARK); } break;
  case 46: { /* a wine jar, its mouth tied shut with cloth */ float z=p.z; float r=z<.08f?.24f:.44f*sqrtf(cl(1-powf((z-.5f)/.62f,2),0,1)); r=fmaxf(r,z>.9f&&z<1.08f?.25f:.18f); put(fmaxf((len(v(p.x,p.y,0))-r)*.6f,fmaxf(z-1.08f,-z)),CLAY);
    put(fmaxf(fabsf(len(v(p.x,p.y,0))-.42f)-.02f,fabsf(z-.66f)-.025f),BARK); { V q=sub(p,v(0,0,1.1f)); q.z*=1.7f; put((len(q)-.29f)*.7f,CREAM);} put(fmaxf(fabsf(len(v(p.x,p.y,0))-.27f)-.035f,fabsf(z-1.03f)-.035f),RED); } break;
  case 47: { /* bamboo water pipes: a tall cane with spouts on four sides */ put(cap(p,v(0,0,0),v(0,0,1.45f),.085f),BAMBOO); for(int i=0;i<3;i++) put(cap(p,v(0,0,.35f+.42f*i),v(0,0,.37f+.42f*i),.105f),BARK);
    for(int i=0;i<4;i++){ float a=i*1.5708f+.785f, x=cosf(a), y=sinf(a); put(cap(p,v(0,0,1.28f),v(.5f*x,.5f*y,1.02f),.06f),BAMBOO); put(cap(p,v(.5f*x,.5f*y,1.02f),v(.52f*x,.52f*y,1.01f),.075f),BARK); put(cap(p,v(.55f*x,.55f*y,.98f),v(.66f*x,.66f*y,.45f),.022f),WATER); }
    { float r=len(v(p.x,p.y,0)); put(fmaxf(fabsf(r-.2f*(1+.5f*(p.z-1.45f)))-.03f,fabsf(p.z-1.55f)-.11f),WOOD); put(fmaxf(r-.19f,fabsf(p.z-1.58f)-.02f),WATER); }
    for(int i=0;i<6;i++){ float a=i*1.05f; put(len(sub(p,v(.2f*cosf(a),.2f*sinf(a),.05f)))-.1f,STONE);} } break;
  case 54: { /* what is left of a fence: a leaning post, a rail in the grass */ put(cap(p,v(0,0,0),v(.20f,-.12f,.92f),.095f),BARK); put(cap(p,v(-.5f,.10f,.05f),v(.28f,.02f,.62f),.055f),WOOD); put(cap(p,v(-.42f,.34f,.05f),v(.46f,.22f,.06f),.055f),WOOD);
    for(int i=0;i<9;i++){ float a=i*.7f, r=.18f+.25f*hash(i,1,4); V b=v(r*cosf(a),r*sinf(a),0); put(cap(p,b,add(b,v(.10f*cosf(a*3),.10f*sinf(a*3),.25f+.25f*hash(i,2,4))),.018f),BLADE);} } break;
  case 55: { put(log_(p,0,0,.48f,.10f),BARK); put(cap(p,v(-.35f,-.25f,.05f),v(.40f,.30f,.05f),.05f),WOOD); for(int i=0;i<8;i++){ float a=i*.8f, r=.14f+.24f*hash(i,1,6); V b=v(r*cosf(a),r*sinf(a),0); put(cap(p,b,add(b,v(.09f*cosf(a*3),.09f*sinf(a*3),.2f+.25f*hash(i,2,6))),.018f),BLADE);} } break;
  case 56: { /* the old coop, fallen in: two posts stand, the roof lies on its side */ float c=1;
    put(cap(p,v(-.1f,-.1f,0),v(-.25f,-.2f,1.9f),.10f),BARK); put(cap(p,v(2.1f,-.1f,0),v(2.25f,.15f,1.35f),.10f),BARK); put(cap(p,v(-.1f,2.1f,0),v(.1f,1.9f,.75f),.10f),BARK); put(log_(p,2.1f,2.1f,.55f,.11f),BARK);
    { V q=sub(p,v(.85f,.75f,.55f)); float a=.42f; V r=v(q.x*cosf(a)+q.z*sinf(a),q.y,-q.x*sinf(a)+q.z*cosf(a)); float hole=len(v(r.x-.5f,r.y-.55f,r.z))-.42f; put(fmaxf(box(r,v(0,0,0),v(1.15f,1.1f,.10f))-.10f*noise(mul(p,6)),-hole)*.6f,NIPA);
      for(int k=-2;k<=2;k++) put(cap(r,v(-1.3f,k*.48f,-.14f),v(1.35f-.2f*(k&1),k*.48f,-.14f),.05f),BAMBOO); }
    { V q=sub(p,v(1.9f,1.5f,.30f)); float a=-.9f; V r=v(q.x*cosf(a)+q.z*sinf(a),q.y,-q.x*sinf(a)+q.z*cosf(a)); put(box(r,v(0,0,0),v(.55f,.62f,.035f)),SAWALI); }
    for(int i=0;i<8;i++){ float a=i*1.9f; V m=v(c+1.15f*cosf(a*1.3f),c+1.15f*sinf(a),.06f); put(cap(p,sub(m,v(.45f*cosf(a),.45f*sinf(a),0)),add(m,v(.45f*cosf(a),.45f*sinf(a),.05f)),.05f),i%3?BAMBOO:WOOD);} 
    { V q=sub(p,v(.1f,2.0f,.16f)); put(fmaxf(fabsf(len(q)-.24f)-.03f,q.z-.03f),CLAY); }
    for(int i=0;i<34;i++){ float a=i*2.4f, r=.3f+1.25f*sqrtf(hash(i,3,8)); V b=v(c+r*cosf(a),c+r*sinf(a),0); if(len(sub(p,b))<.8f) for(int k=0;k<3;k++) put(cap(p,b,add(b,v(.13f*cosf(k*2.1f+i),.13f*sinf(k*2.1f+i),.25f+.4f*hash(i,k,8))),.02f),BLADE);} } break;
  case 57: case 58: { /* the coop: a small house on posts, slats in front, a ramp down */ int big=kind==58; float c=(N-1)/2, w=big?1.55f:1.12f, fl=big?.72f:.62f, wh=big?1.75f:1.25f, top=fl+wh, Y=c+w;
    for(int i=0;i<4;i++) post(p,c+(i&1?w:-w),c+(i&2?w:-w),0,top+.05f,.085f); put(box(p,v(c,c,fl),v(w+.08f,w+.08f,.06f)),big?WOOD:BAMBOO);
    { float sh=box(p,v(c,c,fl+wh/2),v(w,w,wh/2)), in=box(p,v(c,c,fl+wh/2),v(w-.09f,w-.09f,wh/2+.2f)), door=box(p,v(c-.35f*w,Y,fl+.42f),v(.27f,.4f,.42f)), open=box(p,v(c+.38f*w,Y,fl+wh*.55f),v(w*.46f,.3f,wh*.27f)), side=box(p,v(c+w,c,fl+wh*.58f),v(.3f,w*.66f,wh*.25f));
      put(fmaxf(fmaxf(fmaxf(fmaxf(sh,-in),-door),-open),-side),big?WOOD:SAWALI); put(box(p,v(c,c,fl+wh/2),v(w-.2f,w-.2f,wh/2-.05f)),DARK); }
    for(int k=0;k<5;k++){ float x=c+.38f*w+(k-2)*w*.2f; put(cap(p,v(x,Y+.01f,fl+wh*.26f),v(x,Y+.01f,fl+wh*.84f),.032f),BAMBOO); } for(int k=0;k<7;k++){ float y=c+(k-3)*w*.2f; put(cap(p,v(c+w+.01f,y,fl+wh*.31f),v(c+w+.01f,y,fl+wh*.85f),.032f),BAMBOO); }
    for(int k=0;k<3;k++){ float z=fl+.06f+(wh-.1f)*k/2; if(k!=1){ put(cap(p,v(c-w,Y+.04f,z),v(c+w,Y+.04f,z),.05f),BAMBOO); put(cap(p,v(c+w+.04f,c-w,z),v(c+w+.04f,c+w,z),.05f),BAMBOO);} }
    for(int s=-1;s<=1;s+=2) put(cap(p,v(c-.35f*w+s*.3f,Y+.04f,fl),v(c-.35f*w+s*.3f,Y+.04f,fl+.88f),.045f),BARK); put(cap(p,v(c-.35f*w-.34f,Y+.04f,fl+.88f),v(c-.35f*w+.34f,Y+.04f,fl+.88f),.05f),BARK);
    { V a=v(c-.35f*w,Y+.05f,fl), b=v(c-.35f*w,Y+.95f,.04f); for(int s=-1;s<=1;s+=2) put(cap(p,add(a,v(s*.2f,0,0)),add(b,v(s*.2f,0,0)),.04f),BAMBOO); for(int k=1;k<7;k++){ float t=k/7.f; V m=add(mul(a,1-t),mul(b,t)); put(cap(p,add(m,v(-.25f,0,.03f)),add(m,v(.25f,0,.03f)),.035f),WOOD);} }
    { float rise=big?1.9f:1.45f, gb=big?.7f:.55f, z=top-.14f; put(nipa(p,v(c,c,z),w+.42f,w+.38f,rise,gb),NIPA); put(cap(p,v(c,c-gb-.15f,z+rise+.08f),v(c,c+gb+.15f,z+rise+.08f),.11f),NIPA);
      for(int s=-1;s<=1;s+=2) for(int e=-1;e<=1;e+=2) put(cap(p,v(c-s*.24f,c+e*(gb+.1f),z+rise+.34f),v(c+s*.28f,c+e*(gb+.1f),z+rise-.18f),.04f),BAMBOO);
      if(big){ put(box(p,v(c,c+gb+.2f,z+rise+.62f),v(.02f,.3f,.16f)),RED); put(cap(p,v(c,c+gb-.1f,z+rise),v(c,c+gb-.1f,z+rise+.85f),.03f),BARK); } }
    for(int i=0;i<3;i++){ V q=sub(p,v(c+.55f+.3f*i,Y+.42f,.10f)); q.z*=1.6f; put(len(q)-.17f-.05f*noise(mul(p,9)),THATCH);} } break;
  case 59: case 67: { /* a trough cut from a log, empty or full of grain */ V q=sub(p,v(0,.5f,.34f)); float o=fmaxf(sqrtf(q.x*q.x+q.z*q.z)-.30f,fabsf(q.y)-.92f), in=fmaxf(sqrtf(q.x*q.x+(q.z-.10f)*(q.z-.10f))-.23f,fabsf(q.y)-.82f); put(fmaxf(fmaxf(o,-in),q.z-.13f),WOOD);
    for(int s=-1;s<=1;s+=2){ put(box(p,v(0,.5f+s*.62f,.09f),v(.34f,.07f,.09f)),BARK); } if(kind==67){ float h=.05f*noise(v(p.x*5,p.y*5,1))+.03f*noise(mul(p,30)); put(fmaxf(in-.01f,q.z-.04f-h),OCHRE);} } break;
  case 68: { /* a gate, shut */ for(int s=-1;s<=1;s+=2) put(log_(p,s*.48f,0,1.5f,.11f),BARK); put(cap(p,v(-.52f,0,1.36f),v(.52f,0,1.40f),.05f),WOOD); for(int k=0;k<3;k++) put(cap(p,v(-.42f,.05f,.28f+.3f*k),v(.42f,.05f,.28f+.3f*k),.048f),WOOD); put(cap(p,v(-.4f,.1f,.26f),v(.4f,.1f,.9f),.042f),WOOD); } break;
  case 50: case 51: case 52: case 53: kubo(p,kind-50); break;
  case 60: case 61: case 62: case 63: case 66: tree_(p,kind==66?4:kind-60); break;
  case 64: case 65: boulder(p,kind-64); break;
  case 38: { for(int i=0;i<9;i++){ float a=i*.698f; put(len(sub(p,v(.36f*cosf(a),.36f*sinf(a),.08f)))-.13f,ROCK);} for(int i=0;i<5;i++) put(len(sub(p,v(.14f*cosf(i*1.3f),.14f*sinf(i*1.3f),.1f)))-.11f,EMBER);
    { V q=sub(p,v(0,0,.62f)); put(fmaxf(fabsf(len(q)-.34f)-.035f,q.z-.16f),IRON); put(fmaxf(len(v(q.x,q.y,0))-.29f,fabsf(q.z-.1f)-.02f),OCHRE);} for(int i=0;i<3;i++){ float a=i*2.09f+.5f; put(cap(p,v(.46f*cosf(a),.46f*sinf(a),0),v(.03f*cosf(a),.03f*sinf(a),1.5f),.035f),BARK);} put(cap(p,v(0,0,1.45f),v(0,0,.98f),.015f),IRON); } break;
  }
  return best; }

/* Weathered, low-key materials: nothing is brighter than old bone. */
static const float COL[MATS][3]={{98,93,84},{80,56,37},{60,45,33},{92,76,50},{8,7,7},{58,80,80},{98,30,22},{136,120,90},{120,82,36},{36,52,60},{124,108,82},{86,86,79},{96,56,39},{150,84,30},{96,82,51},{86,72,48},{70,75,79},{236,120,34},{112,90,56},{116,92,58},{62,72,32},{58,68,32}};
int main(int argc, char **argv) {
  kind=atoi(argv[1]); frame=atoi(argv[2]); N=atof(argv[3]); float zmax=atof(argv[4]); int SS=3; float side=atof(argv[6]); if(argc>7) turn=atoi(argv[7]);
  /* canvas around the footprint, in game pixels */
  int left=(int)(N*25+side), right=left, up=(int)(zmax*30.6f+14), down=(int)((2*N-1)*12+14+side/2);
  int W=left+right,H=up+down; float *out=calloc(W*H*4,sizeof(float)); int split=argc>8; float *low=split?calloc(W*H*4,sizeof(float)):0; 
  if(kind<=6) build_grid();
  V view=norm(v(1,1,.784f)), L=norm(v(-.25f,.62f,.86f)), L2=norm(v(.8f,.1f,.35f));
  #pragma omp parallel for schedule(dynamic,4)
  for(int j=0;j<H;j++) for(int i=0;i<W;i++) { float acc[4]={0}, gnd[4]={0};
    for(int s=0;s<SS*SS;s++){ float sx=i-left+(s%SS+.5f)/SS, sy=j-up+(s/SS+.5f)/SS;
      float a=sy/12.f,b=sx/25.f; V g=v((a+b)/2,(a-b)/2,0); 
      float t=(zmax+.5f)/view.z; V p=add(g,mul(view,t)); float d=0; int hit=0;
      while(t>0){ p=add(g,mul(view,t)); d=map(p); if(d<(kind<=6?.006f:.012f)){hit=1;break;} t-=fmaxf(d,.008f); }
      if(!hit||split){ /* soft shadow on the ground */
        float sh=0,mn=1,ao; V q=g; q.z=.03f; if(kind<=6){ for(float tt=.05f;tt<12;tt+=.06f+tt*.03f){ V r=add(q,mul(L,tt)); mn=fminf(mn,.5f+3*(r.z-grid(GH,r.x,r.y))/(tt+.3f)); if(mn<0)break; } ao=9; }
        else { float tt=.05f; for(int k=0;k<(kind>=50?260:60)&&tt<9;k++){ float e=map(add(q,mul(L,tt))); mn=fminf(mn,(kind>=50?5:7)*e/tt); if(e<.01f){mn=0;break;} tt+=kind>=50?cl(e*.35f,.02f,.12f):cl(e,.04f,.4f);} ao=map(v(g.x,g.y,.15f)); }
        sh=(1-cl(mn,0,1))*.42f; sh=fmaxf(sh,.4f*cl(1-ao/.45f,0,1)); if(kind>=15&&kind<=18) sh*=.6f;
        if(kind>=50){ sh=fmaxf(0,sh-.09f)*(kind>=60?1.25f:1.6f); float dirt=0; /* bare trodden earth under and before the house */
          if(kind<54){ float qx=fmaxf(fabsf(g.x-2)-2.0f,0), qy=fmaxf(fabsf(g.y-2)-2.0f,0), dd=sqrtf(qx*qx+qy*qy); float path=fmaxf(fabsf(g.y-2)-.55f,fmaxf(g.x-5.7f,3-g.x)); dd=fminf(dd,fmaxf(path,0)); dirt=sst(.62f,.05f,dd+.62f*(fbm(v(g.x*2.2f,g.y*2.2f,3),4)-.45f)+.25f*(noise(v(g.x*13,g.y*13,1))-.5f)); }
          float tone=.62f+.75f*fbm(v(g.x*4,g.y*4,8),4); float dc[3]={74,55,37}; for(int k=0;k<3;k++) gnd[k]+=dc[k]*tone*dirt*(1-sh); sh=dirt+sh*(1-dirt); }
        if(split) gnd[3]+=sh; else acc[3]+=sh; if(!hit) continue; d=map(p); }
      int m=bestm; float e=.02f; V n=norm(v(map(v(p.x+e,p.y,p.z))-map(v(p.x-e,p.y,p.z)),map(v(p.x,p.y+e,p.z))-map(v(p.x,p.y-e,p.z)),map(v(p.x,p.y,p.z+e))-map(v(p.x,p.y,p.z-e))));
      float ao=1,shd=1; int hf=kind<=6;
      if(hf&&m==ROCK){ float d=.035f; n=norm(v(grid(GH,p.x-d,p.y)-grid(GH,p.x+d,p.y),grid(GH,p.x,p.y-d)-grid(GH,p.x,p.y+d),2*d)); }
      if(hf){ ao=cl(1.12f-.33f*fmaxf(0,grid(GB,p.x,p.y)-p.z),.4f,1); for(float tt=.08f;tt<11;tt+=.05f+tt*.03f){ V q=add(p,mul(L,tt)); float e=q.z-grid(GH,q.x,q.y); shd=fminf(shd,.55f+e*5/(tt+.25f)); if(shd<0) break; } }
      else { float occ=0,w=1; for(int k=1;k<=5;k++){ float h=.09f*k*k*.6f; occ+=(h-map(add(p,mul(n,h))))*w; w*=.7f;} ao=cl(1-1.5f*occ,.18f,1);
        float tt=.06f; for(int k=0;k<50&&tt<8;k++){ float h=map(add(p,mul(L,tt))); shd=fminf(shd,6*h/tt); if(h<.006f){shd=0;break;} tt+=cl(h,.03f,.35f);} } shd=cl(shd,0,1);
      float key=cl(dot(n,L),0,1)*shd, fill=cl(dot(n,L2),0,1), sky=.5f+.5f*n.z;
      float c[3]={COL[m][0],COL[m][1],COL[m][2]}; float tx=1;
      if(m==ROCK||m==STONE){ tx=.62f+.75f*fbm(mul(p,3.1f),5); float cr=ridge(v(p.x*1.7f,p.y*1.7f,p.z*2.6f),3); tx*=1-.45f*sst(.58f,.86f,cr); tx*=.74f+.52f*noise(mul(p,13)); float fis=ridge(v(p.x*3.4f+5,p.y*3.4f,p.z*.55f),3); tx*=1-.5f*sst(.6f,.88f,fis);
        float moss=sst(.46f,.74f,n.z+.75f*(fbm(mul(p,1.1f),3)-.5f)-.0f*p.z)*(m==ROCK?.92f:.5f); if(kind==19||kind==20) moss*=.6f; float g2[3]={40,44,24}; for(int k=0;k<3;k++) c[k]=mix(c[k],g2[k],moss);
        if(m==STONE){ float bx=fmodf(p.z+20,.42f); float course=floorf((p.z+20)/.42f), jx=fmodf((fabsf(n.x)>fabsf(n.y)?p.y:p.x)+20+.29f*fmodf(course,2),.58f); if(bx<.05f||jx<.05f) tx*=.38f; tx*=.8f+.4f*hash((int)course,(int)((p.x+20)/.58f),(int)((p.y+20)/.58f)); } }
      else if(m==WOOD||m==BARK||m==BAMBOO){ tx=.5f+.9f*noise(v(p.x*11,p.y*11,p.z*1.6f)); tx*=.72f+.4f*fbm(mul(p,1.7f),3); if(m!=BAMBOO) tx*=.85f+.3f*noise(mul(p,22)); if(kind>=60) tx*=1.45f; else if(kind>=50) tx*=1.18f; }
      else if(m==THATCH){ tx=.35f+1.15f*noise(v(p.x*17,p.y*17,p.z*2.2f)); tx*=.55f+.8f*fbm(mul(p,1.6f),4); float bd=fmodf(p.z*2.3f+10+.3f*noise(mul(p,5)),1); tx*=.78f+.3f*bd; }
      else if(m==NIPA){ int along=fabsf(n.y)>fabsf(n.x); float u=along?p.x:p.y; tx=.42f+.95f*noise(v(u*24,p.z*1.7f,along*9)); tx*=.62f+.62f*fbm(v(p.x*1.5f,p.y*1.5f,p.z*2.4f),4); tx*=.82f+.36f*noise(v(u*60,p.z*3,2)); if(noise(v(p.x*1.1f+4,p.y*1.1f,p.z*.9f))>.66f){ c[0]=78;c[1]=74;c[2]=42; } }
      else if(m==SAWALI){ float u=(fabsf(n.x)>fabsf(n.y)?p.y:p.x)*7.5f+40, w=p.z*7.5f+40; int iu=(int)u, iw=(int)w, over=((iu+iw)>>1)&1; float fu=u-iu-.5f, fw=w-iw-.5f; float bulge=over?1-1.5f*fu*fu:1-1.5f*fw*fw, edge=over?fabsf(fw):fabsf(fu); tx=(over?1.10f:.74f)*bulge*(1-.5f*sst(.36f,.5f,edge)); tx*=.72f+.5f*fbm(mul(p,2.1f),3); tx*=.85f+.3f*hash(iu/2,iw/2,5); }
      else if(m==BLADE){ tx=.55f+.9f*cl(p.z*2.4f,0,1); }
      else if(m==LEAF){ tx=.50f+.85f*noise(mul(p,11)); tx*=.72f+.55f*fbm(mul(p,1.8f),3); float hi=noise(mul(p,19)); if(hi>.68f){ c[0]=86;c[1]=92;c[2]=44; } }
      else if(m==WATER){ float st=noise(v(p.x*8,p.y*8,p.z*1.1f+frame*2.3f)); tx=.75f+.75f*st; if(st>.62f){c[0]=132;c[1]=146;c[2]=142;} }
      else if(m==SAIL){ tx=.55f+.75f*fbm(mul(p,3.2f),4); float q=(kind==16||kind==18)?p.y:p.x; float z=fmodf(p.z*2.6f+20,1); if(z<.12f) tx*=.75f; if(fabsf(p.z-2.6f)<.42f && fmodf(fabsf(q-c[0]*0)+fabsf(p.z-2.6f)+20,.5f)<.2f){c[0]=84;c[1]=30;c[2]=22;} }
      else if(m==CLAY){ tx=.55f+.75f*fbm(mul(p,6),4); if(fabsf(p.z-.62f)<.04f||fabsf(p.z-.75f)<.02f) tx*=.5f; }
      else if(m==RED||m==BLUE){ float q=fmodf((p.x-p.y)*2+40,1); if(kind==13||kind==14) { q=fmodf(p.x*2.2f+40,1); if(q<.3f){c[0]=118;c[1]=104;c[2]=78;} } tx=.45f+.95f*fbm(mul(p,3.5f),4); }
      float lit=.27f*sky*ao*ao+1.2f*key+(hf?.17f:.50f)*fill*ao+(hf?0:.07f); if(m==GOLD) lit=.5f; if(m==EMBER) lit=.75f+.5f*noise(mul(p,9)); if(m==DARK) lit=.5f; if(m==WATER) lit=.45f+.6f*key+.2f*sky;
      for(int k=0;k<3;k++){ float warm=k==0?1.05f:k==2?.92f:1; acc[k]+=cl(c[k]*tx*lit*mix(k==2?1.06f:k==0?.95f:1,warm,key),0,255); } acc[3]+=1+1000; }
    float hits=floorf(acc[3]/1001.f+1e-3f), rest=acc[3]-hits*1001; int o=(j*W+i)*4; float n=SS*SS; float al=(hits+fmaxf(rest,0))/n;
    for(int k=0;k<3;k++) out[o+k]= al>0? acc[k]/n/al : 0; out[o+3]=al*255; if(split){ float g=gnd[3]/n; for(int k=0;k<3;k++) low[o+k]=g>0?gnd[k]/n/g:0; low[o+3]=g*255; } }
  FILE*f=fopen(argv[5],"wb"); int hd[4]={W,H,left,up}; fwrite(hd,4,4,f); fwrite(out,4,W*H*4,f); if(split) fwrite(low,4,W*H*4,f); fclose(f); return 0; }
