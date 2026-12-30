#include <vector>
#include <cmath>
#include <iostream>
#include <algorithm>
#include <cstdio>
#include <string>
#include <chrono>
using namespace std;
using Ar=vector<float>;
using Img=vector<unsigned char>;
int w,h;
Img load(string file,bool resize){
 string cmd="convert "+file+" -alpha off -depth 8 "+(resize?" -filter triangle -resize "+to_string(w)+"x"+to_string(h)+"! ":"")+" rgb:-";
 FILE *f=popen(cmd.c_str(),"r");Img a(w*h*3);if(fread(a.data(),1,a.size(),f)!=a.size())exit(3);if(pclose(f))exit(4);return a;
}
Ar gray(const Img &a){
 Ar y(w*h);for(int i=0;i<w*h;i++)y[i]=.2126*a[i*3]+.7152*a[i*3+1]+.0722*a[i*3+2];return y;
}
Ar blur(Ar a,int k){
 Ar b(a.size());
 for(int j=0;j<3;j++){
  for(int y=0;y<h;y++){
   int d=y*w;float sum=0;
   for(int x=-k;x<=k;x++)sum+=a[d+max(0,x)];
   for(int x=0;x<w;x++){b[d+x]=sum/(2*k+1);sum+=a[d+min(w-1,x+k+1)]-a[d+max(0,x-k)];}
  }
  for(int x=0;x<w;x++){
   float sum=0;for(int y=-k;y<=k;y++)sum+=b[x+max(0,y)*w];
   for(int y=0;y<h;y++){a[y*w+x]=sum/(2*k+1);sum+=b[x+min(h-1,y+k+1)*w]-b[x+max(0,y-k)*w];}
  }
 }
 return a;
}
int main(int argc,char**argv){
 if(argc!=7)return 1;
 auto t=chrono::steady_clock::now();
 w=atoi(argv[1]);h=atoi(argv[2]);Img a=load(argv[3],false),ref=load(argv[4],true);
 string mode=argv[6];
 const bool curve=mode=="curve",local=mode=="local",safe=mode=="safe",area=mode=="area";
 const double gain=curve||safe||local||area?75.:atof(argv[6]);
 Ar Y=gray(a),B=gray(ref),delta(w*h);
 for(int i=0;i<w*h;i++)delta[i]=clamp((B[i]*1.11f-4.f)-Y[i],-110.f,110.f);
 Ar small=blur(delta,max(2,w/155)),broad=blur(delta,w/43);
 // E20-C3. Smooth the local maximum of the raw luminance. Give a bright
 // highlight and its neighbouring metal grain a shared correction strength.
 Ar neighborhood;
 if(local){
  const int r=max(2,int(round(w/418.)));
  Ar tmp(w*h),mx(w*h);
  for(int y=0;y<h;y++)for(int x=0;x<w;x++){
   float peak=0; for(int a=max(x-r,0);a<=min(x+r,w-1);a++) peak=max(peak,Y[y*w+a]);
   tmp[y*w+x]=peak;
  }
  for(int y=0;y<h;y++)for(int x=0;x<w;x++){
   float peak=0;for(int a=max(y-r,0);a<=min(y+r,h-1);a++)peak=max(peak,tmp[a*w+x]);
   mx[y*w+x]=peak;
  }
  neighborhood=blur(mx,max(1,r/2));
 }
 Ar protect;
 if(area){
  protect.resize(w*h);
  for(int i=0;i<w*h;i++){
  float adjust=clamp(.38f*small[i]+.36f*broad[i],-55.f,55.f);
  float sat=clamp(1-(a[i*3]-a[i*3+1])/95.f,.15f,1.f);
  adjust*=gain*.01*sat*min(1.f,min((Y[i]+10)/48.f,(267-Y[i])/45.f));

   const float u=clamp((Y[i]+adjust-208.f)/32.f,0.f,1.f);
   protect[i]=u*u*(3.f-2.f*u);
  }
  protect=blur(protect,max(1,int(round(w/836.))));
 }
 for(int i=0;i<w*h;i++){
  float adjust=clamp(.38f*small[i]+.36f*broad[i],-55.f,55.f);
  float sat=clamp(1-(a[i*3]-a[i*3+1])/95.f,.15f,1.f);
  adjust*=gain*.01*sat*min(1.f,min((Y[i]+10)/48.f,(267-Y[i])/45.f));
  // No positional mask. All policies only change positive corrections.
  if(adjust>0 && local){
   const float u=clamp((neighborhood[i]-200.f)/50.f,0.f,1.f);
   adjust*=1.f-u*u*(3.f-2.f*u);
  }
  if(adjust>0 && curve){
   const float u=clamp((Y[i]-180.f)/70.f,0.f,1.f);
   adjust*=1.f-u*u*(3.f-2.f*u);
  }
  if(area && adjust>0){
   // Joint protection for a cluster of highlights, with a soft guard on isolated peaks.
   const float u=clamp((Y[i]-145.f)/45.f,0.f,1.f);
   adjust*=1.f-.65f*clamp(protect[i],0.f,1.f)*u*u*(3.f-2.f*u);
  }
  if(adjust>0 && (safe||area)){
   const float room=255-max({a[i*3],a[i*3+1],a[i*3+2]});
   // Soft minimum between the 75% increment and half the remaining range.
   if(adjust>=.65f*room)adjust=.5f*room;
   else if(adjust>.35f*room){
    const float d=adjust-.35f*room;
    adjust-=d*d/(.6f*room);
   }
  }
  for(int j=0;j<3;j++)a[3*i+j]=clamp(a[3*i+j]+adjust+.5f,0.f,255.f);
 }
 string cmd="convert -size "+to_string(w)+"x"+to_string(h)+" -depth 8 rgb:- -define png:compression-level=2 "+argv[5];
 FILE *f=popen(cmd.c_str(),"w");if(fwrite(a.data(),1,a.size(),f)!=a.size())return 5;if(pclose(f))return 6;
 cout<<argv[5]<<" "<<chrono::duration<double>(chrono::steady_clock::now()-t).count()<<endl;
}
