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
