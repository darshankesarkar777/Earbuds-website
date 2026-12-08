#include <bits/stdc++.h>
using namespace std;
struct V{double x,y,z;V operator-(const V&o)const{return{x-o.x,y-o.y,z-o.z};}V operator+(const V&o)const{return{x+o.x,y+o.y,z+o.z};}V operator*(double s)const{return{x*s,y*s,z*s};}};
V cr(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};} double dt(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
typedef array<double,10> Q;
double ev(const Q&q,V v){return q[0]*v.x*v.x+2*q[1]*v.x*v.y+2*q[2]*v.x*v.z+2*q[3]*v.x+q[4]*v.y*v.y+2*q[5]*v.y*v.z+2*q[6]*v.y+q[7]*v.z*v.z+2*q[8]*v.z+q[9];}
int main(int c,char**g){
 FILE*f=fopen(g[1],"rb");int nv,nf;fread(&nv,4,1,f);fread(&nf,4,1,f);vector<V>P(nv);vector<array<int,3>>F(nf);
 for(auto&p:P){float a[3];fread(a,4,3,f);p={a[0],a[1],a[2]};} for(auto&t:F)fread(t.data(),4,3,f);fclose(f);
 int target=atoi(g[3]);vector<Q>q(nv,Q{});vector<vector<int>>vf(nv);vector<char>dead(nf,0);vector<int>ver(nv,0);
 for(int i=0;i<nf;i++){auto&t=F[i];V n=cr(P[t[1]]-P[t[0]],P[t[2]]-P[t[0]]);double l=sqrt(dt(n,n));for(int k:t)vf[k].push_back(i);if(l<1e-12)continue;n=n*(1/l);double d=-dt(n,P[t[0]]),w=l;
  double a[4]={n.x,n.y,n.z,d};for(int k:t){int m=0;for(int r=0;r<4;r++)for(int s=r;s<4;s++)q[k][m++]+=w*a[r]*a[s];}}
 struct E{double c;int a,b,va,vb;V p;bool operator<(const E&o)const{return c>o.c;}};priority_queue<E>H;
 auto push=[&](int a,int b){Q s;for(int i=0;i<10;i++)s[i]=q[a][i]+q[b][i];V cand[3]={(P[a]+P[b])*0.5,P[a],P[b]};double best=1e300;V bp=cand[0];for(V v:cand){double e=ev(s,v);if(e<best){best=e;bp=v;}}
  V d=P[a]-P[b];H.push({best+1e-4*dt(d,d),a,b,ver[a],ver[b],bp});};
 for(auto&t:F)for(int k=0;k<3;k++){int a=t[k],b=t[(k+1)%3];if(a<b)push(a,b);}
 int alive=nf;
 while(alive>target&&!H.empty()){E e=H.top();H.pop();if(ver[e.a]!=e.va||ver[e.b]!=e.vb)continue;int a=e.a,b=e.b;
  set<int>na,nb;int shared=0;for(int i:vf[a])if(!dead[i])for(int k:F[i])if(k!=a)na.insert(k);for(int i:vf[b])if(!dead[i])for(int k:F[i])if(k!=b)nb.insert(k);
  for(int k:na)if(nb.count(k))shared++; if(shared!=2)continue;
  bool bad=0;for(int s=0;s<2&&!bad;s++){int v=s?b:a,o=s?a:b;for(int i:vf[v]){if(dead[i])continue;auto t=F[i];if(t[0]==o||t[1]==o||t[2]==o)continue;V p[3],r[3];for(int k=0;k<3;k++){p[k]=P[t[k]];r[k]=t[k]==v?e.p:p[k];}
    V n0=cr(p[1]-p[0],p[2]-p[0]),n1=cr(r[1]-r[0],r[2]-r[0]);if(dt(n0,n1)<=0.3*sqrt(dt(n0,n0)*dt(n1,n1))){bad=1;break;}}}
  if(bad)continue;
  P[a]=e.p;for(int i=0;i<10;i++)q[a][i]+=q[b][i];ver[a]++;ver[b]++;
  for(int i:vf[b]){if(dead[i])continue;auto&t=F[i];if(t[0]==a||t[1]==a||t[2]==a){dead[i]=1;alive--;}else{for(int&k:t)if(k==b)k=a;vf[a].push_back(i);}}
  vf[b].clear();vector<int>nw;set<int>nn;for(int i:vf[a])if(!dead[i]){nw.push_back(i);for(int k:F[i])if(k!=a)nn.insert(k);}vf[a]=nw;for(int k:nn)push(a,k);}
 vector<int>m(nv,-1);vector<V>OP;vector<array<int,3>>OF;for(int i=0;i<nf;i++)if(!dead[i]){auto t=F[i];for(int&k:t){if(m[k]<0){m[k]=OP.size();OP.push_back(P[k]);}k=m[k];}OF.push_back(t);}
 f=fopen(g[2],"wb");nv=OP.size();nf=OF.size();fwrite(&nv,4,1,f);fwrite(&nf,4,1,f);for(auto&p:OP){float a[3]={(float)p.x,(float)p.y,(float)p.z};fwrite(a,4,3,f);}for(auto&t:OF)fwrite(t.data(),4,3,f);fclose(f);}
