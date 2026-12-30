// Archived 1672x941 profile plus selectable input dimensions.
#include "filters.hpp"
float ramp(float a,float b,float v){float u=clamp((v-a)/(b-a),0.f,1.f);return u*u*(3-2*u);}
void writeimg(Img &a,string fn){
 string s="convert -size "+to_string(w)+"x"+to_string(h)+" -depth 8 rgb:- -define png:compression-level=2 "+fn;
 auto f=popen(s.c_str(),"w");if(!f||fwrite(a.data(),1,a.size(),f)!=a.size()||pclose(f))exit(8);
}
int main(int argc,char**argv){
 bool active=string(argv[1])=="P";
 w=argc>3?atoi(argv[2]):1672;h=argc>3?atoi(argv[3]):941;if(w<128||h<128||w>8192||h>8192)return 12;int n=w*h;
 auto base=gray(load("off.png",true)),on=gray(load("on.png",true));
 Img img=load("current.png",false),mat(n);
 auto fp=fopen("material.raw","rb");if(!fp||fread(mat.data(),1,n,fp)!=n)return 2;fclose(fp);
 Ar a=gray(img),d(n),z(n),q(n);
 for(int i=0;i<n;i++){d[i]=on[i]-base[i];z[i]=a[i]-base[i]-.75f*d[i];}
 auto b=blur(z,6);
 Img group(3*n);
 auto f=fopen("groups.raw","rb");if(active&&(!f||fread(group.data(),1,n*3,f)!=n*3))return 4;if(f)fclose(f);
 auto light=blur(d,4);
 Img v;
 for(int zidx: {-1,1}){
  if(zidx==1&&!active)break;
  string key=vector<string>{"V","D","O","J"}[zidx+1];
  double cnt[4096]={},total[4096]={};
  auto idx=[&](int i){return mat[i]*16+(zidx<0?0:group[i*3+zidx]);};
  for(int i=0;i<n;i++){int m=idx(i);cnt[m]++;total[m]+=clamp(b[i],-32.f,32.f);}
  for(int i=0;i<n;i++){int m=idx(i);q[i]=.85f*total[m]/(cnt[m]+n*.005);}
  auto prior=blur(q,3);
  Ar err(n),off(n);Img out=img,est(n*3);
  for(int i=0;i<n;i++){
   float bias=prior[i];
   off[i]=base[i]+bias;
   err[i]=clamp(d[i]-a[i]+off[i],-80.f,80.f);
   for(int j=0;j<3;j++)est[3*i+j]=clamp(off[i]+.5f,0.f,255.f);
  }

  auto sm=blur(err,5),bro=blur(err,13);
  Ar corr(n);
  for(int i=0;i<n;i++){
   float gate=ramp(1,16,light[i]);
   float dx=.84f*clamp(.84f*sm[i]+.16f*bro[i],-36.f,36.f)*gate;
   if(dx>0)dx*=1-ramp(162,220,a[i]);else dx*=ramp(4,45,a[i])*(1-.52f*ramp(214,249,a[i]));
   corr[i]=dx;
  }
  auto local=blur(corr,3);
  for(int i=0;i<n;i++){
   float dx=local[i]*clamp(1-(img[3*i]-img[3*i+1])/95.f,.15f,1.f);
   if(dx>0)dx=min(dx,.48f*max(0,244-max({img[3*i],img[3*i+1],img[3*i+2]})));
   else dx=max(dx,-.5f*min({img[3*i],img[3*i+1],img[3*i+2]}));
   for(int j=0;j<3;j++)out[3*i+j]=clamp(img[3*i+j]+dx+.5f,0.f,255.f);
  }
  if(!active){writeimg(out,"res.png");return 0;}
  if(zidx<0){v=out;continue;}
  Img mask(n);
  auto fm=fopen("step.raw","rb");if(!fm||fread(mask.data(),1,n,fm)!=n)return 9;fclose(fm);
  for(int i=0;i<n;i++)if(mask[i])for(int j=3*i;j<3*i+3;j++)v[j]=out[j];
  writeimg(v,"res.png");
 }
}
