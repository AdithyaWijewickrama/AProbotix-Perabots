import os
from pathlib import Path
s=(Path(os.environ['MAZE_SRC'])/'firmware/esp32s3_brain/esp32s3_brain.ino').read_text()
s=s.replace('if (edge(c, r, h2) != OPEN || h2 ==', 'if ((fixClues && (stalledEdges[c][r] & (1u << h2))) || edge(c, r, h2) != OPEN || h2 ==')
s=s.replace('float sc = bd - (bonus ? bonusArr[c][r] : 0);','''float sc = bd - (bonus ? bonusArr[c][r] : 0);
      if (bonus && mode && (c!=c0 || r!=r0)) {
        int walls=0,opens=0;
        for(int d=0;d<4;d++){walls+=sureWall(c,r,d);opens+=sureOpen(c,r,d);}
        const int dist=abs(c-c0)+abs(r-r0);
        const bool near=dist==1 && bd<2.1f;
        bool take= near && (mode==1 || (mode==2 && wallCount(c,r)>=2) || (mode==3 && walls>=3) || (mode==4 && opens==1) || (mode==5 && opens==1 && walls>=1));
        if (take)sc-=leaf;
      }'''.replace('wallCount(c,r)','walls'))
s=s.replace('bd > pickSc + bonusMax','bd > pickSc + bonusMax + leaf')
s=s.replace('    showMajority();','    /* offline */')
Path('trial.h').write_text(s)
