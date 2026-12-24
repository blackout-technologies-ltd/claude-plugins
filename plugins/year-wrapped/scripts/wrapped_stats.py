#!/usr/bin/env python3
"""Year-in-review numbers for a git repository.

Usage: python3 wrapped_stats.py <repo> <year> [branch]
Prints JSON. Compares the branch's last commit before 1 Jan <year> with
its tip (or its last commit of the year, if the year is over).
GitHub data is added when the gh CLI is signed in; SonarCloud data when
SONAR_TOKEN and SONAR_PROJECT are set (SONAR_HOST defaults to sonarcloud.io).
"""
import collections, json, os, re, subprocess, sys, urllib.request, base64

repo, year = sys.argv[1], int(sys.argv[2])
branch = sys.argv[3] if len(sys.argv) > 3 else None

def git(*a, inp=None):
    r = subprocess.run(['git', *a], cwd=repo, capture_output=True, text=True, input=inp)
    return r.stdout

if not branch:
    for b in ('origin/develop', 'origin/main', 'origin/master', 'HEAD'):
        if git('rev-parse', '--verify', '-q', b).strip():
            branch = b; break

start, end = f'{year}-01-01', f'{year + 1}-01-01'
base = git('rev-list', '-1', f'--before={start}', branch).strip()
tip = git('rev-list', '-1', f'--before={end}', branch).strip()
rng = ['--since', start, '--until', end]

SRC = re.compile(r'\.(kt|kts|java|swift|m|mm|ts|tsx|js|jsx|py|go|rb|rs|cs|php|dart|scala|c|cc|cpp|h|hpp|vue|svelte)$')
TEST_PATH = re.compile(r'(^|/)(test|tests|spec|specs|__tests__|androidTest|testDebug|UnitTests|UITests|[^/]*Tests?)(/|$)|(_test|\.test|\.spec|Test|Tests|Spec)\.[a-z]+$')
SKIP = re.compile(r'(^|/)(node_modules|vendor|Pods|Carthage|build|dist|generated|third_party|\.gradle|buildSrc|fastlane|scripts|tools|\.github|\.claude)/|\.gradle\.kts$')
ATTR = re.compile(r'^\s*(@Test\b|\[Test(Method)?\]|#\[test\])')
DECL = re.compile(r'^\s*(def test_|func test|func Test|(it|test)\()')

def count_tests(txt):
    # One per test: an attribute line, or a test-named declaration not already under one
    n, pending = 0, False
    for line in txt.splitlines():
        if not line.strip():
            continue
        if ATTR.match(line):
            n += 1; pending = True; continue
        if DECL.match(line) and not pending:
            n += 1
        if not line.lstrip().startswith('@'):
            pending = False
    return n

def snapshot(rev):
    if not rev:
        return None
    entries = []
    for line in git('ls-tree', '-r', rev).splitlines():
        meta, path = line.split('\t', 1)
        if SRC.search(path) and not SKIP.search(path):
            entries.append((meta.split()[2], path))
    blobs = git('cat-file', '--batch', inp=''.join(b + '\n' for b, _ in entries))
    texts, i = [], 0
    for _ in entries:
        nl = blobs.index('\n', i)
        size = int(blobs[i:nl].split()[2])
        # --batch sizes are bytes; slice on bytes for safety
        body_start = nl + 1
        chunk = blobs[body_start:].encode()[:size].decode(errors='replace')
        texts.append(chunk)
        i = body_start + len(chunk) + 1
    langs, main, test, big = collections.Counter(), [0, 0], [0, 0], []
    lines_by_ext = collections.Counter()
    tests = 0
    for (_, path), txt in zip(entries, texts):
        n = txt.count('\n')
        ext = path.rsplit('.', 1)[1]
        if TEST_PATH.search(path):
            test[0] += 1; test[1] += n; tests += count_tests(txt)
        else:
            main[0] += 1; main[1] += n; langs[ext] += 1; lines_by_ext[ext] += n; big.append((n, path))
    big.sort(reverse=True)
    return {
        'rev': rev[:10],
        'source_files_by_ext': dict(langs.most_common()),
        'main_lines_by_ext': dict(lines_by_ext.most_common()),
        'main_files': main[0], 'main_lines': main[1],
        'test_files': test[0], 'test_lines': test[1], 'test_cases': tests,
        'test_to_main_ratio': round(test[1] / max(1, main[1]), 2),
        'avg_main_file_lines': round(main[1] / max(1, main[0]), 1),
        'main_files_over_500': sum(1 for n, _ in big if n > 500),
        'main_files_over_300': sum(1 for n, _ in big if n > 300),
        'largest_main_files': big[:15],
    }

out = {'repo': os.path.basename(os.path.abspath(repo)), 'year': year, 'branch': branch,
       'baseline_commit': base or None, 'end_commit': tip}
log = git('log', branch, *rng, '--no-merges', '--format=%aN\t%ad', '--date=format:%Y-%m').splitlines()
out['commits'] = len(log)
out['merge_commits'] = len(git('log', branch, *rng, '--merges', '--format=%h').splitlines())
out['commits_by_author'] = dict(collections.Counter(l.split('\t')[0] for l in log).most_common())
out['commits_by_month'] = dict(sorted(collections.Counter(l.split('\t')[1] for l in log).items()))
out['commits_starting_fix'] = len(git('log', branch, *rng, '--no-merges', '-i', '--grep=^fix', '--format=%h').splitlines())
if base:
    out['diff_shortstat'] = git('diff', '--shortstat', base, tip).strip()
out['tags'] = [l for l in git('tag', '--sort=creatordate', '--format=%(creatordate:short) %(refname:short)').splitlines()
               if start <= l[:10] < end]
out['before'], out['after'] = snapshot(base), snapshot(tip)

def gh(*a):
    r = subprocess.run(['gh', *a], cwd=repo, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None

prs = gh('pr', 'list', '--state', 'merged', '--limit', '2000', '--search', f'merged:{start}..{year}-12-31',
         '--json', 'number,title,baseRefName,mergedAt,author')
if prs:
    p = json.loads(prs)
    out['prs_merged'] = len(p)
    out['prs_by_base'] = dict(collections.Counter(x['baseRefName'] for x in p))
    out['prs_by_month'] = dict(sorted(collections.Counter(x['mergedAt'][:7] for x in p).items()))
    out['prs_by_author'] = dict(collections.Counter(x['author']['login'] for x in p).most_common())
    rel_base = re.compile(r'^(master|main|release.*|production|prod)$')
    out['release_prs'] = [f"{x['mergedAt'][:10]} #{x['number']} {x['title']}" for x in sorted(p, key=lambda x: x['mergedAt'])
                          if rel_base.match(x['baseRefName'])]
    out['ticket_keys_in_pr_titles'] = len({k for x in p for k in re.findall(r'\b[A-Z][A-Z0-9]+-\d+\b', x['title'])})
    out['pr_titles'] = [f"{x['mergedAt'][:10]} #{x['number']} [{x['baseRefName']}] {x['title']}"
                        for x in sorted(p, key=lambda x: x['mergedAt'])]
rel = gh('release', 'list', '--limit', '200', '--json', 'name,tagName,publishedAt')
if rel:
    out['releases'] = [r for r in json.loads(rel) if (r.get('publishedAt') or '')[:4] == str(year)]

tok, proj = os.environ.get('SONAR_TOKEN'), os.environ.get('SONAR_PROJECT')
if tok and proj:
    host = os.environ.get('SONAR_HOST', 'https://sonarcloud.io')
    sb = os.environ.get('SONAR_BRANCH', branch.split('/')[-1])
    auth = 'Basic ' + base64.b64encode(f'{tok}:'.encode()).decode()
    def sonar(path):
        req = urllib.request.Request(host + path, headers={'Authorization': auth})
        return json.load(urllib.request.urlopen(req, timeout=30))
    try:
        keys = 'coverage,line_coverage,ncloc,code_smells,bugs,vulnerabilities,duplicated_lines_density,sqale_rating,reliability_rating,security_rating'
        m = sonar(f'/api/measures/component?component={proj}&branch={sb}&metricKeys={keys}')
        out['sonar_now'] = {x['metric']: x.get('value') for x in m['component']['measures']}
        h = sonar(f'/api/measures/search_history?component={proj}&branch={sb}&metrics=coverage,code_smells&from={start}&ps=1000')
        out['sonar_history'] = {x['metric']: [(y['date'][:10], y.get('value')) for y in x['history'] if 'value' in y][:1]
                                + [(y['date'][:10], y.get('value')) for y in x['history'] if 'value' in y][-1:]
                                for x in h['measures']}
    except Exception as e:
        out['sonar_error'] = str(e)

print(json.dumps(out, indent=1))
