/* What has to be fast: triangles laid into a texture, distances to a body, and cloth that falls over it. sculpt.py calls it. */
#include <math.h>
#include <stdlib.h>
#include <string.h>
/* ---- triangles in texture space -> per-texel triangle and barycentrics */
void raster(int nt,const float*uv,const int*tri,int W,int H,int*out,float*bary){
 for(int i=0;i<W*H;i++)out[i]=-1;
 for(int t=0;t<nt;t++){const float*a=uv+2*tri[3*t],*b=uv+2*tri[3*t+1],*c=uv+2*tri[3*t+2];
  float x0=fminf(a[0],fminf(b[0],c[0])),x1=fmaxf(a[0],fmaxf(b[0],c[0])),y0=fminf(a[1],fminf(b[1],c[1])),y1=fmaxf(a[1],fmaxf(b[1],c[1]));
  int i0=(int)floorf(x0-.5f),i1=(int)ceilf(x1+.5f),j0=(int)floorf(y0-.5f),j1=(int)ceilf(y1+.5f);if(i0<0)i0=0;if(j0<0)j0=0;if(i1>=W)i1=W-1;if(j1>=H)j1=H-1;
  float d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);if(fabsf(d)<1e-12f)continue;float id=1.f/d;
  for(int j=j0;j<=j1;j++)for(int i=i0;i<=i1;i++){float px=i+.5f,py=j+.5f;float u=((px-a[0])*(c[1]-a[1])-(py-a[1])*(c[0]-a[0]))*id,v=((b[0]-a[0])*(py-a[1])-(b[1]-a[1])*(px-a[0]))*id;
   if(u>=-1e-4f&&v>=-1e-4f&&u+v<=1.0002f){out[j*W+i]=t;bary[2*(j*W+i)]=u;bary[2*(j*W+i)+1]=v;}}}}
/* ---- distance field lookup */
static inline float look(const float*f,const int*n,const float*o,float h,const float*p,float*g){
 float q[3];int i[3];for(int k=0;k<3;k++){float x=(p[k]-o[k])/h;if(x<0.f)x=0.f;if(x>n[k]-1.001f)x=n[k]-1.001f;i[k]=(int)x;q[k]=x-i[k];}
 #define A(a,b,c) f[((i[0]+a)*n[1]+i[1]+b)*n[2]+i[2]+c]
 float c000=A(0,0,0),c001=A(0,0,1),c010=A(0,1,0),c011=A(0,1,1),c100=A(1,0,0),c101=A(1,0,1),c110=A(1,1,0),c111=A(1,1,1);
 float x=q[0],y=q[1],z=q[2];float c00=c000+(c100-c000)*x,c01=c001+(c101-c001)*x,c10=c010+(c110-c010)*x,c11=c011+(c111-c011)*x;float c0=c00+(c10-c00)*y,c1=c01+(c11-c01)*y;
 g[2]=(c1-c0)/h;g[1]=((c10+(c11-c10)*z)-(c00+(c01-c00)*z))/h;float d0=(c000+(c001-c000)*z)*(1-y)+(c010+(c011-c010)*z)*y,d1=(c100+(c101-c100)*z)*(1-y)+(c110+(c111-c110)*z)*y;g[0]=(d1-d0)/h;return c0+(c1-c0)*z;}
/* ---- cloth: many small steps, one sweep each */
void cloth(int n,float*x,const float*w,int m,const int*e,const float*L,const float*al,const float*phi,const int*dim,const float*org,float h,float skin,float fric,float sr,const float*grav,float damp,int frames,int sub,float dt,const float*tg,const float*tk,const float*wind){
 float*v=calloc(3*n,4),*p=malloc(12*n),*r0=malloc(12*n);memcpy(r0,x,12*n);int*pair=0,np=0,cap=0;float s=dt/sub,is=1.f/s,is2=is*is;int hn=1<<17;int*head=malloc(4*hn),*nx=malloc(4*n);float cs=sr*2.4f;
 for(int f=0;f<frames;f++){
  if(sr>0.f&&f%2==0){np=0;for(int i=0;i<hn;i++)head[i]=-1;
   #define HH(a,b,c) ((unsigned)((a)*73856093^(b)*19349663^(c)*83492791)&(hn-1))
   for(int i=0;i<n;i++){int a=(int)floorf(x[3*i]/cs),b=(int)floorf(x[3*i+1]/cs),c=(int)floorf(x[3*i+2]/cs);unsigned k=HH(a,b,c);
    for(int A_=-1;A_<=1;A_++)for(int B_=-1;B_<=1;B_++)for(int C_=-1;C_<=1;C_++)for(int j=head[HH(a+A_,b+B_,c+C_)];j>=0;j=nx[j]){float dx=x[3*i]-x[3*j],dy=x[3*i+1]-x[3*j+1],dz=x[3*i+2]-x[3*j+2];if(dx*dx+dy*dy+dz*dz<cs*cs){float ex=r0[3*i]-r0[3*j],ey=r0[3*i+1]-r0[3*j+1],ez=r0[3*i+2]-r0[3*j+2];if(ex*ex+ey*ey+ez*ez<sr*sr*7.f)continue;if(np>=cap){cap=cap?cap*2:65536;pair=realloc(pair,8*cap);}pair[2*np]=i;pair[2*np+1]=j;np++;}}
    nx[i]=head[k];head[k]=i;}}
  for(int q=0;q<sub;q++){float ph=(f*sub+q)*s;
   for(int i=0;i<n;i++){memcpy(p+3*i,x+3*i,12);if(w[i]<=0.f){if(tg){for(int k=0;k<3;k++)x[3*i+k]=tg[3*i+k];}continue;}for(int k=0;k<3;k++){v[3*i+k]+=(grav[k]+(wind?wind[k]*(1.f+.6f*sinf(ph*2.1f+x[3*i]*3.f+x[3*i+2]*2.f)):0.f))*s;x[3*i+k]+=v[3*i+k]*s;}if(tg&&tk&&tk[i]>0.f)for(int k=0;k<3;k++)x[3*i+k]+=(tg[3*i+k]-x[3*i+k])*tk[i];}
   for(int z=0;z<m;z++){int c=(q&1)?m-1-z:z;int a=e[2*c],b=e[2*c+1];float wa=w[a],wb=w[b],W=wa+wb;if(W<=0.f)continue;float dx=x[3*a]-x[3*b],dy=x[3*a+1]-x[3*b+1],dz=x[3*a+2]-x[3*b+2],l=sqrtf(dx*dx+dy*dy+dz*dz);if(l<1e-9f)continue;float A2=al[c];if(A2<0.f){if(l>L[c])continue;A2=-A2;}float g=(l-L[c])/(W+A2*is2)/l;x[3*a]-=dx*g*wa;x[3*a+1]-=dy*g*wa;x[3*a+2]-=dz*g*wa;x[3*b]+=dx*g*wb;x[3*b+1]+=dy*g*wb;x[3*b+2]+=dz*g*wb;}
   for(int c=0;c<np;c++){int a=pair[2*c],b=pair[2*c+1];float wa=w[a],wb=w[b],W=wa+wb;if(W<=0.f)continue;float dx=x[3*a]-x[3*b],dy=x[3*a+1]-x[3*b+1],dz=x[3*a+2]-x[3*b+2],l2=dx*dx+dy*dy+dz*dz,R=2.f*sr;if(l2>=R*R||l2<1e-12f)continue;float l=sqrtf(l2),g=(l-R)/W/l*.6f;x[3*a]-=dx*g*wa;x[3*a+1]-=dy*g*wa;x[3*a+2]-=dz*g*wa;x[3*b]+=dx*g*wb;x[3*b+1]+=dy*g*wb;x[3*b+2]+=dz*g*wb;}
   if(phi)for(int i=0;i<n;i++){if(w[i]<=0.f)continue;float g[3];float d=look(phi,dim,org,h,x+3*i,g)-skin;if(d<0.f){float l=sqrtf(g[0]*g[0]+g[1]*g[1]+g[2]*g[2]);if(l<1e-6f)continue;float nn[3]={g[0]/l,g[1]/l,g[2]/l};for(int k=0;k<3;k++)x[3*i+k]-=nn[k]*d;float t[3],dn=0;for(int k=0;k<3;k++){t[k]=x[3*i+k]-p[3*i+k];dn+=t[k]*nn[k];}for(int k=0;k<3;k++)x[3*i+k]-=(t[k]-dn*nn[k])*fric;}}
   for(int i=0;i<n;i++)for(int k=0;k<3;k++)v[3*i+k]=(x[3*i+k]-p[3*i+k])*is*damp;
  }}
 free(v);free(p);free(r0);free(pair);free(head);free(nx);}
