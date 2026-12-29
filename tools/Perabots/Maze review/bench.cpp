#include <cassert>
#include <fstream>
#include <string>
#include <vector>
#include <cstdio>
int mode=0;bool fixClues=false;
float bias=1, cost=0, leaf=0;
#include "trial.h"
std::vector<std::string> maps;
int idx(int c,int r,int h){return 4*(9*r+c)+h;}
void observe(const std::string& grid,int c,int r,int depth){
 for(int h=0;h<4;h++){
  int x=c,y=r;
  for(int i=0;i<depth && inGrid(x,y);i++){
   bool w=grid[idx(x,y,h)]=='#';
   edgeRef(x,y,h)[w?1:0]=5;
   if(w)break;
   x+=DC[h];y+=DR[h];
  }
 }
}
int sim(const std::string& grid,int depth,int &turns,bool verbose=false){
 mazeInit();int c=0,r=0,h=0;turns=0;
 for(int i=0;i<240;i++){
  observe(grid,c,r,depth);
  if(!mazeVisited[c][r]){
    mazeVisited[c][r]=true; visitedCells++;
    evidence[c][r].floorConfirmed=true;seen[c][r]=FLOOR;
  }else repeatEntries++;
  if(verbose)printf(" %d%d",c+1,r+1);
  if(!nextPlan(c,r,h))return -1;
  if(pathN==1){
    if(c!=END_C || r!=END_R || exploring || rechecking)return -1;
    if(verbose)puts("");
    return repeatEntries;
  }
  int n=1;
  while(n<pathN && pathC[n]==c && pathR[n]==r)n++;
  if(n>=pathN)return -1;
  if(h!=pathH[n])turns++;
  h=pathH[n];
  assert(grid[idx(c,r,h)]=='o');
  c=pathC[n];r=pathR[n];
 }
 return -1;
}
void clues(){
 std::string a;std::ifstream("previous.txt")>>a;
 mazeInit();
 for(int c=0;c<9;c++)for(int r=0;r<4;r++)observe(a,c,r,1);
 for(auto e:std::vector<std::vector<int>>{{7,0,1},{7,1,0},{8,2,0}}){
  int c=e[0],r=e[1],h=e[2];
  stalledEdges[c][r]|=1<<h;stalledEdges[c+DC[h]][r+DR[h]]|=1<<((h+2)%4);
 }
 for(bool mode:{false,true}){
  fixClues=mode;int blue,green,R,L,n;
  assert(mazeClues(blue,green,R,L,&n));printf("blocked-aware %d >> right %d left %d length %d\n",mode,R,L,n);
 }
}
int main(){
 clues();
 std::ifstream f("maps.txt");std::string name,s;
 while(f>>name>>s)maps.push_back(s);
 for(mode=0;mode<=5;mode++)for(float le:{0.8f,1.6f,2.5f,4.5f}){
  if(!mode&&le>1)continue;
  leaf=mode?le:0;
  printf("mode %d leaf %.1f",mode,leaf);
  for(int depth:{1,2,3,10}){
   int sum=0,nt=0,errs=0,last=-1;
   for(int k=0;k<(int)maps.size();k++){
    int turns;int z=sim(maps[k],depth,turns);
    if(z<0)errs++;
    if(!k)last=z;
    sum+=z;nt+=turns;
   }
   printf("  %2d/%3d/%3d/%d",last,sum,nt,errs);
  }
  puts("");
 }
}
