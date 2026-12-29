#include <cassert>
#include <fstream>
#include <string>
#include <vector>
#include <cstdio>
int mode=0;
#ifdef CANDIDATE
float scaleExit,nearReward,detour;
#include "trial.h"
#else
#include "esp32s3_brain.ino"
#endif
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
  if(verbose)fprintf(stderr,"%c%d ",65+c,r+1);
  if(!nextPlan(c,r,h))return -1;
  if(pathN==1){
    if(c!=END_C || r!=END_R || exploring || rechecking)return -1;
    if(verbose)puts("");
    #ifdef CANDIDATE
    assert(visitedCells==36);
    for(int x=0;x<COLS;x++)for(int y=0;y<ROWS;y++)for(int z=0;z<4;z++)assert(edgeSymbol(x,y,z)==grid[idx(x,y,z)]);
    #endif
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

 int blue,green,R,L,n;
 assert(mazeClues(blue,green,R,L,&n));
 fprintf(stderr,"previous R%d L%d length=%d\n",R,L,n);
 #ifdef CANDIDATE
 assert(R==5 && L==4 && n==17);
 assert(edgeSymbol(7,1,0)=='!' && edgeSymbol(7,2,2)=='!');
 assert(edgeSymbol(8,2,0)=='!' && edgeSymbol(8,3,2)=='!');
 assert(!confirmOpening(7,1,0,2,0));
 assert(confirmOpening(7,1,0,4,0) && edgeSymbol(7,1,0)=='o');
 #else
 assert(R==4 && L==3 && n==17);
 #endif
}
int main(){
 clues();
 std::ifstream f("maps.txt"); std::string name,s;

 while(f>>name>>s)maps.push_back(s);
 for (float w:{0.28f,0.32f,0.36f,0.4f,0.44f})for(float nr:{.8f,1.f,1.3f})for(float de:{8.f,24.f}) {
  detour=de;nearReward=nr;scaleExit=w;
  int sum=0,ts=0;
  printf("%.2f %.1f %.1f",w,nr,de);
  for(int depth:{1,2,3}){
   int last=-1;
   for(int k=0;k<(int)maps.size();k++){
    int turns;int z=sim(maps[k],depth,turns,false);
    assert(z>=0);
    if(!k)last=z;
    sum+=z;ts+=turns;
   }
   printf(" %2d",last);
  }
  printf(" %d %d\n",sum,ts);
 }
}
