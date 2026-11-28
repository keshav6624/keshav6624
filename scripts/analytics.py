import os,json,urllib.request,datetime as dt,html,collections
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'assets'; P.mkdir(exist_ok=True)
Q='''query($login:String!,$from:DateTime!,$to:DateTime!,$cursor:String){user(login:$login){followers{totalCount} repositories(first:100,after:$cursor,ownerAffiliations:OWNER,privacy:PUBLIC){totalCount pageInfo{hasNextPage endCursor} nodes{name isFork stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}} contributionsCollection(from:$from,to:$to){totalCommitContributions totalPullRequestContributions totalIssueContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'''
def request(query,variables):
 r=urllib.request.Request('https://api.github.com/graphql',data=json.dumps({'query':query,'variables':variables}).encode(),headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json','User-Agent':'profile-analytics'})
 with urllib.request.urlopen(r,timeout=60) as f: d=json.load(f)
 if d.get('errors'): raise RuntimeError(d['errors'])
 return d['data']['user']
def svg(name,title,body,h=220):
 s=f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="{h}" viewBox="0 0 900 {h}" role="img"><title>{html.escape(title)}</title><rect x="1" y="1" width="898" height="{h-2}" rx="16" fill="#101827" stroke="#303e56"/><g font-family="system-ui, sans-serif" fill="#e5edf7">{body}</g></svg>'
 (P/name).write_text(s,encoding='utf-8')
def t(x,y,s,size=16,color='#e5edf7',weight=400): return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{html.escape(str(s))}</text>'
def header(s): return t(28,36,s,22,'#67e8f9',700)
def rect(x,y,w,h,c): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{c}"/>'
def main():
 now=dt.datetime.now(dt.timezone.utc); start=(now-dt.timedelta(days=364)).replace(hour=0,minute=0,second=0,microsecond=0); v={'login':'keshav6624','from':start.isoformat(),'to':now.isoformat(),'cursor':None}; u=request(Q,v); repos=u['repositories']['nodes']; page=u['repositories']['pageInfo']; c=u['contributionsCollection']; total=u['repositories']['totalCount']
 while page['hasNextPage']:
  v['cursor']=page['endCursor']; r=request(Q,v)['repositories']; repos+=r['nodes']; page=r['pageInfo']
 cal=c['contributionCalendar']; days=sorted([d for w in cal['weeks'] for d in w['contributionDays']],key=lambda d:d['date']); longest=run=0
 for d in days:
  run=run+1 if d['contributionCount'] else 0; longest=max(longest,run)
 current=0
 for i,d in enumerate(reversed(days)):
  if not d['contributionCount']:
   if i==0 and d['date']==now.date().isoformat(): continue
   break
  current+=1
 vals=[('Public repositories',total),('Stars received',sum(r['stargazerCount'] for r in repos)),('Followers',u['followers']['totalCount']),('Contributions / 365d',cal['totalContributions']),('Commits / 365d',c['totalCommitContributions']),('Pull requests / 365d',c['totalPullRequestContributions']),('Issues / 365d',c['totalIssueContributions']),('Current / best streak',f'{current} / {longest} days')]
 b=header('GitHub analytics')
 for i,(label,value) in enumerate(vals):
  x=28+(i%4)*217;y=76+(i//4)*74;b+=t(x,y,label,13,'#a6b6cc')+t(x,y+30,value,23,'#e5edf7',700)
 svg('stats.svg','GitHub analytics',b+t(28,222,'Public data available to workflow • Updated '+now.date().isoformat(),12,'#a6b6cc'),245)
 b=header('Contribution activity • trailing year'); colors=['#263349','#164e63','#0e7490','#06b6d4','#67e8f9']
 for i,w in enumerate(cal['weeks']):
  for d in w['contributionDays']:
   n=d['contributionCount']; level=0 if n==0 else 1 if n<=2 else 2 if n<=5 else 3 if n<=10 else 4
   b+=rect(28+i*15,58+(dt.date.fromisoformat(d['date']).weekday()+1)%7*15,12,12,colors[level])
 b+=t(28,185,f"{cal['totalContributions']} contributions  •  Less",14,'#a6b6cc')
 for i,col in enumerate(colors): b+=rect(270+i*16,173,12,12,col)
 svg('contributions.svg','Contribution heatmap',b+t(356,185,'More',14,'#a6b6cc'),205)
 # Split into short windows so each repository has fewer than 100 daily nodes.
 commits=collections.Counter()
 commit_query="""query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){contributionsCollection(from:$from,to:$to){commitContributionsByRepository(maxRepositories:100){contributions(first:100){nodes{occurredAt commitCount} pageInfo{hasNextPage}}}}}}"""
 first=start.replace(hour=0,minute=0,second=0,microsecond=0)
 while first<=now:
  last=min(now,first+dt.timedelta(days=89,hours=23,minutes=59,seconds=59))
  chunk=request(commit_query,{'login':'keshav6624','from':first.isoformat(),'to':last.isoformat()})['contributionsCollection']
  for repo in chunk['commitContributionsByRepository']:
   conn=repo['contributions']
   if conn['pageInfo']['hasNextPage']: raise RuntimeError('Unexpected commit pagination; retaining previous cards')
   for n in conn['nodes']: commits[n['occurredAt'][:10]]+=n['commitCount']
  first=last+dt.timedelta(seconds=1)
 weeks=[sum(commits[d['date']] for d in w['contributionDays']) for w in cal['weeks']]; maximum=max(weeks+[1]); b=header('Weekly commit activity • trailing year')
 for i,n in enumerate(weeks):
  h=round(120*n/maximum); b+=rect(28+i*15,178-max(h,1),11,max(h,1),'#a78bfa' if n else '#263349')
 b+=t(28,201,'Older',12,'#a6b6cc')+t(810,201,'Recent',12,'#a6b6cc')+t(28,226,f'Peak week: {maximum if any(weeks) else 0} commits • Up to 100 contributing repositories',13,'#a6b6cc');svg('commits.svg','Weekly commit activity',b,245)
 langs=collections.Counter()
 for r in repos:
  if not r['isFork']:
   for e in r['languages']['edges']: langs[e['node']['name']]+=e['size']
 b=header('Repository language distribution'); palette=['#67e8f9','#a78bfa','#34d399','#fbbf24','#f472b6','#94a3b8']; top=langs.most_common(5); rest=sum(langs.values())-sum(n for _,n in top)
 if rest: top.append(('Other',rest))
 denom=sum(langs.values()) or 1; x=28
 for i,(name,n) in enumerate(top):
  width=844*n/denom;b+=rect(x,58,width,20,palette[i]);x+=width;b+=t(28+(i%3)*285,112+(i//3)*29,f'{name}  {100*n/denom:.1f}%',15,palette[i])
 if not top: b+=t(28,110,'No language data available')
 svg('languages.svg','Languages by repository bytes',b+t(28,177,'Public non-fork repositories • code volume, not proficiency',12,'#a6b6cc'),195)
if __name__=='__main__': main()
