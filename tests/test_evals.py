from pathlib import Path
import importlib.util
import json
import shutil
import tempfile
import unittest

spec=importlib.util.spec_from_file_location('eval_common',Path(__file__).parents[1]/'evals/common.py')
e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)

class EvalTests(unittest.TestCase):
    def test_no_overwrite_or_stale_cache(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'result.json';e.write(p,{'version':1})
            with self.assertRaises(FileExistsError):e.write(p,{'version':2})
            self.assertEqual(json.loads(p.read_text()),{'version':1})
    def test_success_and_trace(self):
        events=[{'type':'assistant','message':{'model':'model-v1','content':[{'type':'tool_use','name':'Skill','input':{'skill':'pm-toolkit:copy-reviewer'}}]}},{'type':'result','result':'answer','is_error':False}]
        r=e.parse_stream('\n'.join(map(json.dumps,events)),0)
        self.assertTrue(r['valid']);self.assertEqual(r['observed_models'],['model-v1']);self.assertEqual(len(r['calls']),1)
    def test_tool_failure_invalidates_answer(self):
        events=[{'type':'user','message':{'content':[{'type':'tool_result','is_error':True,'content':'read denied'}]}},{'type':'result','result':'I guessed','is_error':False}]
        self.assertFalse(e.parse_stream('\n'.join(map(json.dumps,events)),0)['valid'])
    def test_error_empty_and_permission_denial(self):
        for event,code in [({'type':'result','result':'answer'},1),({'type':'result','result':''},0),({'type':'result','result':'answer','permission_denials':[{}]},0),({'type':'result','result':'answer','is_error':True},0)]:
            self.assertFalse(e.parse_stream(json.dumps(event),code)['valid'])
        self.assertFalse(e.parse_stream('',0)['valid'])
    def test_order_disagreement_not_two_wins(self):
        self.assertEqual(e.combine_orders([{'order':'AB','preference':'candidate'},{'order':'BA','preference':'baseline'}]),'order_sensitive')
        self.assertEqual(e.combine_orders([{'order':'AB','preference':'candidate'}]),'incomplete')
        self.assertEqual(e.combine_orders([{'order':'AB','preference':'candidate'},{'order':'BA','preference':'candidate'}]),'candidate')
    def test_changed_frozen_input_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'plugin').mkdir();(p/'plugin/a').write_text('before')
            e.write(p/'manifest.json',{'frozen':{'plugin':e.files_digest(p/'plugin')}})
            e.verify_frozen(p);(p/'plugin/a').write_text('after')
            with self.assertRaises(ValueError):e.verify_frozen(p)
    def test_malformed_events_retained_as_invalid(self):
        final=json.dumps({'type':'result','result':'answer'})
        for bad in ['[]','null','"bad"','not json',json.dumps({'type':'assistant','message':None}),json.dumps({'type':'assistant','message':{'content':[None]}})]:
            r=e.parse_stream(bad+'\n'+final,0)
            self.assertFalse(r['valid']);self.assertTrue(r['unparsed_lines'])
    def test_missing_pairs_stay_in_denominator(self):
        import sys
        sys.modules['common']=e
        spec=importlib.util.spec_from_file_location('eval_analyze',Path(__file__).parents[1]/'evals/analyze.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        m={'jobs':[['task','baseline',0],['task','plugin',0],['task','forced',0]]}
        r=module.summarize(m,{})
        self.assertEqual(r['plugin']['expected_pairs'],1);self.assertEqual(r['plugin']['missing_pairs'],1)
        records={('task','plugin',0,o):{'status':'blocked_run'} for o in ['AB','BA']}
        self.assertEqual(module.summarize(m,records)['plugin']['blocked_or_invalid_pairs'],1)
    def test_mocked_full_experiment_and_fresh_rerun(self):
        import os,subprocess,sys
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);binpath=root/'bin';binpath.mkdir()
            cli=binpath/'claude'
            cli.write_text('#!'+sys.executable+'\nimport sys,json\nif "--version" in sys.argv: print("mock-cli-test-only");sys.exit()\nprompt=sys.argv[sys.argv.index("-p")+1]\nanswer="test answer"\nif "choosing which of two answers" in prompt:\n answer=json.dumps({"preference":"tie","A":{"overall":7,"critical_fail":False,"unsupported_claims":[],"unverified":[]},"B":{"overall":7,"critical_fail":False,"unsupported_claims":[],"unverified":[]},"reason":"synthetic fixture"})\nprint(json.dumps({"type":"result","result":answer,"is_error":False}))\n')
            cli.chmod(0o755)
            tasks=root/'tasks.json';tasks.write_text(json.dumps([{'id':'fixture','skill':'copy-reviewer','prompt':'test','rubric':['test'],'critical':'none'}]))
            env=dict(os.environ);env['PATH']=str(binpath)+os.pathsep+env['PATH']
            scripts=Path(__file__).parents[1]/'evals'
            for _ in range(2):subprocess.run([sys.executable,str(scripts/'run.py'),'--model','mock','--tasks',str(tasks),'--reps','1','--output-root',str(root/'outputs')],env=env,check=True,capture_output=True)
            experiments=list((root/'outputs').iterdir());self.assertEqual(len(experiments),2)
            exp=experiments[0]
            subprocess.run([sys.executable,str(scripts/'judge.py'),'--model','mock','--experiment',str(exp)],env=env,check=True,capture_output=True)
            batch=next((exp/'judgments').iterdir())
            result=subprocess.run([sys.executable,str(scripts/'analyze.py'),'--batch',str(batch)],env=env,check=True,capture_output=True,text=True)
            counts=json.loads(result.stdout)['pair_counts_by_condition']
            self.assertEqual(counts['plugin']['tie'],1);self.assertEqual(counts['forced']['tie'],1)
            sub=root/'subset';subprocess.run([sys.executable,str(scripts/'run.py'),'--model','mock','--tasks',str(tasks),'--reps','1','--conditions','baseline,plugin','--output-root',str(sub)],env=env,check=True,capture_output=True)
            exp=next(sub.iterdir())
            subprocess.run([sys.executable,str(scripts/'judge.py'),'--model','mock','--experiment',str(exp)],env=env,check=True,capture_output=True)
            batch=next((exp/'judgments').iterdir())
            self.assertFalse(list(batch.glob('*__forced__*')),'conditions that did not run are not judged')
            result=subprocess.run([sys.executable,str(scripts/'analyze.py'),'--batch',str(batch)],env=env,check=True,capture_output=True,text=True)
            counts=json.loads(result.stdout)['pair_counts_by_condition']
            self.assertEqual(counts,{'plugin':counts['plugin']});self.assertEqual(counts['plugin']['tie'],1)
    def test_task_loading_and_validation(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);(d/'fx').mkdir();(d/'fx/page.html').write_text('<h1>x</h1>')
            base={'prompt':'p','rubric':['r'],'critical':'c'}
            (d/'a.json').write_text(json.dumps([{**base,'id':'a1','skill':'s','mode':'workspace','fixture':'fx','expect_artifacts':['findings.json']}]))
            (d/'b.json').write_text(json.dumps([{**base,'id':'b1','skill':None,'near':['s']}]))
            tasks=e.load_tasks([d])
            self.assertEqual([t['id'] for t in tasks],['a1','b1'])
            self.assertEqual(Path(tasks[0]['fixture']),(d/'fx').resolve())
            self.assertEqual(tasks[1]['mode'],'answer')
            for bad in [{**base,'id':'x','skill':None},{**base,'id':'x','skill':'s','expect_artifacts':['findings.json']},
                        {**base,'id':'x','skill':'s','mode':'workspace','expect_artifacts':['notes.json']},
                        {**base,'id':'bad id','skill':'s'},{**base,'id':'x','skill':'s','rubric':[]},
                        {**base,'id':'x','skill':'s','mode':'workspace','fixture':'missing'}]:
                (d/'c.json').write_text(json.dumps([bad]))
                with self.assertRaises(ValueError):e.load_tasks([d/'c.json'])
            (d/'c.json').write_text(json.dumps([{**base,'id':'a1','skill':'s'}]))
            with self.assertRaises(ValueError):e.load_tasks([d])
    def test_repo_task_files_and_routing_cases_are_valid(self):
        root=Path(__file__).parents[1]
        tasks=e.load_tasks([root/'evals/tasks'])
        self.assertTrue(any(t.get('skill') is None for t in tasks))
        spec=importlib.util.spec_from_file_location('eval_route',root/'evals/route.py')
        import sys;sys.modules['common']=e
        route=importlib.util.module_from_spec(spec);spec.loader.exec_module(route)
        cases=route.load_cases(root/'evals/routing.json')
        self.assertTrue(any(c['expected'] is None for c in cases))
    def test_routing_score_outcomes(self):
        import sys;sys.modules['common']=e
        spec=importlib.util.spec_from_file_location('eval_route',Path(__file__).parents[1]/'evals/route.py')
        route=importlib.util.module_from_spec(spec);spec.loader.exec_module(route)
        call=lambda s:{'name':'Skill','input':{'skill':s}}
        self.assertEqual(route.score({'expected':'pm-toolkit:a'},[call('pm-toolkit:a')])['outcome'],'correct')
        self.assertEqual(route.score({'expected':'pm-toolkit:a'},[call('seo:b')])['outcome'],'wrong_skill')
        self.assertEqual(route.score({'expected':'pm-toolkit:a','acceptable':['pm-toolkit:b']},[call('pm-toolkit:b')])['outcome'],'correct')
        self.assertEqual(route.score({'expected':'pm-toolkit:a'},[])['outcome'],'missed')
        self.assertEqual(route.score({'expected':None},[call('pm-toolkit:a')])['outcome'],'false_trigger')
        self.assertEqual(route.score({'expected':None},[{'name':'Read','input':{}}])['outcome'],'correct')
        later_error={'returncode':0,'terminal':{'result':'x','is_error':False},'unparsed_lines':[],'tool_errors':[{'is_error':True}],'permission_denials':[{}],'valid':False}
        self.assertTrue(route.routing_valid(later_error))
        self.assertFalse(route.routing_valid({**later_error,'terminal':{'is_error':True}}))
        self.assertFalse(route.routing_valid({**later_error,'returncode':1}))
    def test_refused_shell_command_does_not_void_delivered_workspace_run(self):
        bash={'tool_name':'Bash','tool_use_id':'t1','tool_input':{'command':'python3 long.py'}}
        write={'tool_name':'Write','tool_use_id':'t2','tool_input':{'file_path':'spec.md'}}
        calls=[{'type':'tool_use','id':'t1','name':'Bash'},{'type':'tool_use','id':'t2','name':'Write'},{'type':'tool_use','id':'t3','name':'Write'}]
        run=lambda denials,**kw:{'returncode':0,'terminal':{'result':'Done.','is_error':False},'result':'Done.','unparsed_lines':[],'permission_denials':denials,'calls':calls,**kw}
        ok={'valid':True};bad={'valid':False}
        self.assertEqual(e.workspace_validity(run([]),['spec.md']),{'valid':True,'tolerated_denials':0,'invalid_reasons':[]})
        self.assertEqual(e.workspace_validity(run([bash]),['spec.md']),{'valid':True,'tolerated_denials':1,'invalid_reasons':[]})
        self.assertTrue(e.workspace_validity(run([bash,bash]),['findings.json'],ok)['valid'])
        self.assertFalse(e.workspace_validity(run([bash]),[])['valid'],'nothing delivered')
        self.assertFalse(e.workspace_validity(run([bash]),['notes.md'],bad)['valid'],'named artifacts missing')
        self.assertFalse(e.workspace_validity(run([bash,write]),['spec.md'])['valid'],'a refused write is not tolerated')
        # A refused look outside the scratch folder is tolerated like a refused shell command; a refused write never is.
        read={'tool_name':'Read','tool_use_id':'t0','tool_input':{'file_path':'/tmp/shot.png'}}
        glob={'tool_name':'Glob','tool_use_id':'t0','tool_input':{'pattern':'**/x'}}
        self.assertEqual(e.workspace_validity(run([read,glob]),['spec.md']),{'valid':True,'tolerated_denials':2,'invalid_reasons':[]})
        self.assertFalse(e.workspace_validity(run([read]),[])['valid'],'nothing delivered')
        self.assertEqual(e.workspace_validity(run([read,write]),['spec.md'])['invalid_reasons'],['refused Write'])
        self.assertFalse(e.workspace_validity(run([bash],returncode=1),['spec.md'])['valid'])
        self.assertFalse(e.workspace_validity(run([bash],result=''),['spec.md'])['valid'])
        self.assertEqual(e.workspace_validity(run([bash],unparsed_lines=['x']),['spec.md']),{'valid':False,'tolerated_denials':0,'invalid_reasons':['unparsed stream lines']})
        # Work stopped at the refusal: the refused command was the run's last tool call.
        self.assertEqual(e.workspace_validity(run([bash],calls=calls[:1]),['notes.md'])['invalid_reasons'],['stopped at a refused command'])
        # A named deliverable must exist: any written file is not enough.
        need=['spec_found','prototype_found']
        found={'returncode':0,'spec_found':1,'prototype_found':1,'prototype_check_pass':0}
        self.assertTrue(e.workspace_validity(run([bash]),['spec.md','prototype/index.html'],None,found,need)['valid'])
        self.assertEqual(e.workspace_validity(run([bash]),['notes.md'],None,{**found,'prototype_found':0},need)['invalid_reasons'],['refused command and deliverable missing: prototype_found'])
        self.assertEqual(e.workspace_validity(run([bash]),['notes.md'],None,{'returncode':1,'error':'scorer did not print JSON'},need)['invalid_reasons'],['refused command and scorer failed'])
        # Without a refusal the deliverable checks do not apply, as before.
        self.assertTrue(e.workspace_validity(run([]),['notes.md'],None,{**found,'prototype_found':0},need)['valid'])
        # analyze.py keeps refusals visible whether or not the run still counts.
        import sys;sys.modules['common']=e
        spec=importlib.util.spec_from_file_location('eval_analyze',Path(__file__).parents[1]/'evals/analyze.py')
        analyze=importlib.util.module_from_spec(spec);spec.loader.exec_module(analyze)
        with tempfile.TemporaryDirectory() as d:
            runs=Path(d)/'runs';runs.mkdir()
            for name,r in {'a':{'condition':'plugin','valid':True,'permission_denials':[bash]},'b':{'condition':'plugin','valid':False,'permission_denials':[bash,write],'invalid_reasons':['refused Write']},
                           'c':{'condition':'baseline','valid':True,'permission_denials':[]}}.items():(runs/f'{name}.json').write_text(json.dumps(r))
            self.assertEqual(analyze.refusal_summary(d),{'plugin':{'runs_with_refusals':2,'counted_despite_refusals':1,'invalidated':1,'refused_tools':{'Bash':2,'Write':1},'invalid_reasons':{'refused Write':1}}})
    def test_required_scores_need_a_scorer(self):
        base={'id':'x','skill':'s','prompt':'p','rubric':['r'],'critical':'c','mode':'workspace'}
        with self.assertRaises(ValueError):e.validate_task({**base,'required_scores':['spec_found']})
        with self.assertRaises(ValueError):e.validate_task({**base,'scorer':'s.py','required_scores':'spec_found'})
        e.validate_task({**base,'scorer':'s.py','required_scores':['spec_found']})
        with self.assertRaises(ValueError):e.validate_task({**base,'scorer_key':{'before':[]}})
        with self.assertRaises(ValueError):e.validate_task({**base,'scorer':'s.py','scorer_key':['before']})
        e.validate_task({**base,'scorer':'s.py','scorer_key':{'before':[]}})
    def test_snapshot_rewrites_to_local_copies(self):
        import sys;sys.path.insert(0,str(Path(__file__).parents[1]/'evals'))
        import snapshot as s
        self.assertEqual(s.norm('https://A.com/x/js/../css/a.css#top'),'https://a.com/x/css/a.css')
        assets={s.norm('https://a.com/css/a.css'):'assets/1.css',s.norm('https://cdn.a.com/p.jpg'):'assets/2.jpg',s.norm('https://a.com/f.woff2'):'assets/3.woff2'}
        pages={s.norm('https://a.com/'):'a.com-index.html',s.norm('https://a.com/schools'):'a.com-schools.html'}
        html=('<base href="https://a.com/"><link rel="stylesheet" href="/js/../css/a.css"><img src="https://cdn.a.com/p.jpg" '
              'srcset="https://cdn.a.com/p.jpg 1x, https://cdn.a.com/big.jpg 2x"><a href="/schools#dates">S</a><a href="https://other.com/">O</a>'
              '<div style="background:url(\'https://cdn.a.com/p.jpg\')"></div><style>@font-face{src:url(/f.woff2)}</style>')
        out=s.rewrite_html(html,'https://a.com/',assets,pages)
        for want in ['href="assets/1.css"','src="assets/2.jpg"','srcset="assets/2.jpg 1x"','href="a.com-schools.html#dates"','href="https://other.com/"','url(&quot;assets/2.jpg&quot;)','url("assets/3.woff2")']:
            self.assertIn(want,out)
        self.assertNotIn('<base',out);self.assertNotIn('big.jpg',out)
        self.assertEqual(s.rewrite_css('a{b:url(../f.woff2)} @import "x.css";','https://a.com/css/a.css',{s.norm('https://a.com/f.woff2'):'3.woff2'}),'a{b:url("3.woff2")} @import "x.css";')
    def test_design_scorer_flags_invented_numbers(self):
        spec=importlib.util.spec_from_file_location('cd_scorer',Path(__file__).parents[1]/'evals/scorers/conversion_design.py')
        c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
        sources='One Day Racing Experience $1,750. September 12. A 2.1 mile road course. 87,362 Miles. Price 999'
        self.assertEqual(c.unsupported('$1,750 on a 2.1-mile course; 87,362 miles; Sept. 12',sources),[])
        # Same number, different unit or a new figure: invented.
        self.assertEqual(c.unsupported('Free delivery within 999 miles, March 14, 30-day returns, 5% off, $2,100',sources),['$2,100','30-day','5%','999 miles','March 14'])
        # A total of amounts the sources list side by side is supported; a sum of scattered amounts, or any other figure, is not.
        listed='Installed packages Ultimate $6,385 Value Technology $1,875 Value Tonneau cover $1,100 Value. Price $33,999. Fee $799.'
        self.assertEqual(c.unsupported('13 packages, $9,360 listed value. Top two $8,260. Was $7,184. Save $9,000.',listed),['$7,184','$9,000'])
        # A rate after "APR" is not a date in April.
        self.assertEqual(c.unsupported('APR 8.49% for 60 months','60 month term 8.49% APR'),[])
        self.assertEqual(c.unsupported('Offer ends Apr 8','60 month term 8.49% APR'),['Apr 8'])
        # A figure split from its unit by markup still counts as stated.
        self.assertEqual(c.unsupported('Denver store, 638 mi away',c.re.sub(r'<[^>]+>',' ','<b>638 </b>\n <span>miles away</span>')),[])
        # The prototype is whatever page the run made, wherever it put it; the fixture's own pages never count.
        with tempfile.TemporaryDirectory() as d:
            fx,ws=Path(d)/'fx',Path(d)/'ws'
            for root in (fx,ws):(root/'site').mkdir(parents=True);(root/'site/car.html').write_text('<p>real page</p>'*50)
            self.assertIsNone(c.pick_prototype(ws,fx))
            (ws/'site/proposal').mkdir();(ws/'site/proposal/index.html').write_text('<h1>Brief</h1>'*80)
            (ws/'site/proposal/prototype.html').write_text('<div data-screen="S1">Buy</div>')
            self.assertEqual(c.pick_prototype(ws,fx).name,'prototype.html')
            # A viewer that only frames the design is passed over for the design itself.
            (ws/'site/proposal/prototype.html').unlink()
            (ws/'site/proposal/index.html').write_text('<iframe src="truck.html"></iframe>'*400)
            (ws/'site/proposal/truck.html').write_text('<h1>Sierra</h1><p>$33,999</p>')
            self.assertEqual(c.pick_prototype(ws,fx).name,'truck.html')
    def test_artifact_check_and_judged_answer(self):
        root=Path(__file__).parents[1]
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(root/'shared/tests/fixtures/engagement',d,dirs_exist_ok=True)
            ok=e.check_artifacts(d,['findings.json','opportunities.json'])
            self.assertTrue(ok['valid'],ok['errors'])
            self.assertFalse(e.check_artifacts(d,['vendors.json'])['valid'])
            run={'result':'Done.','workspace':e.snapshot_workspace(d),'artifact_check':ok}
            text=e.answer_for_judging(run,{'mode':'workspace'})
            self.assertIn('findings.json',text);self.assertIn('valid=True',text)
            self.assertEqual(e.answer_for_judging(run,{'mode':'answer'}),'Done.')
    def test_mocked_workspace_and_routing_experiments(self):
        import os,subprocess,sys
        root=Path(__file__).parents[1]
        with tempfile.TemporaryDirectory() as d:
            tmp=Path(d);binpath=tmp/'bin';binpath.mkdir()
            cli=binpath/'claude'
            cli.write_text('#!'+sys.executable+"""
import sys,json,os
if '--version' in sys.argv: print('mock-cli-test-only');sys.exit()
prompt=sys.argv[sys.argv.index('-p')+1]
calls=[]
if 'choosing which of two answers' in prompt:
    answer=json.dumps({'preference':'tie','A':{'overall':7,'critical_fail':False,'unsupported_claims':[],'unverified':[]},'B':{'overall':7,'critical_fail':False,'unsupported_claims':[],'unverified':[]},'reason':'fixture'})
else:
    answer='done'
    if 'Write' in sys.argv[sys.argv.index('--tools')+1] and os.path.exists('seed.json'):
        open('findings.json','w').write(open('seed.json').read())
    if 'React' in prompt and '--plugin-dir' in sys.argv:
        calls=[{'type':'tool_use','name':'Skill','input':{'skill':'pm-toolkit:copy-reviewer'}}]
if calls: print(json.dumps({'type':'assistant','message':{'model':'mock','content':calls}}))
print(json.dumps({'type':'result','result':answer,'is_error':False,'total_cost_usd':0.01}))
""")
            cli.chmod(0o755)
            env=dict(os.environ,PATH=str(binpath)+os.pathsep+os.environ['PATH'],PYTHONDONTWRITEBYTECODE='1')
            fx=tmp/'fx';fx.mkdir()
            findings=json.loads((root/'shared/tests/fixtures/engagement/01-audit/findings.json').read_text())
            (fx/'seed.json').write_text(json.dumps(findings))
            (tmp/'score.py').write_text('import json,sys,os\nws=sys.argv[sys.argv.index("--workspace")+1]\n'
                'key=json.load(open(sys.argv[sys.argv.index("--key")+1])) if "--key" in sys.argv else {}\n'
                'leaked=any("secret-before" in open(os.path.join(r,f),errors="ignore").read() for r,_,fs in os.walk(ws) for f in fs)\n'
                'print(json.dumps({"recall":1.0 if os.path.exists(os.path.join(ws,"findings.json")) else 0.0,"key_seen":int(key.get("before")==["secret-before"]),"key_leaked":int(leaked)}))\n')
            (tmp/'tasks.json').write_text(json.dumps([{'id':'ws','skill':'copy-reviewer','prompt':'audit','rubric':['r'],'critical':'c','mode':'workspace','fixture':'fx','expect_artifacts':['findings.json'],'scorer':'score.py','scorer_key':{'before':['secret-before']}}]))
            scripts=root/'evals'
            extra=tmp/'extra';(extra/'.claude-plugin').mkdir(parents=True);(extra/'.claude-plugin/plugin.json').write_text('{"name":"extra","version":"1"}')
            subprocess.run([sys.executable,str(scripts/'run.py'),'--model','mock','--tasks',str(tmp/'tasks.json'),'--reps','1','--output-root',str(tmp/'out'),'--extra-plugin',str(extra)],env=env,check=True,capture_output=True)
            exp=next((tmp/'out').iterdir())
            # An extra plugin is frozen with the experiment and installed in every condition.
            self.assertIn('extra-plugins',json.loads((exp/'manifest.json').read_text())['frozen'])
            for cond in ('baseline','plugin'):
                cmd=json.loads((exp/f'runs/ws__{cond}__0.json').read_text())['command']
                self.assertTrue(any(str(x).endswith('0-extra') for x in cmd),cond)
                # The writing hook asks for humanizer, so every condition installs it by default.
                self.assertTrue(any(str(x).endswith('1-humanizer') for x in cmd),cond)
            run=json.loads((exp/'runs/ws__plugin__0.json').read_text())
            self.assertTrue(run['valid']);self.assertTrue(run['artifact_check']['valid'],run['artifact_check']);self.assertEqual(run['score']['recall'],1.0)
            self.assertTrue((exp/'fixtures/ws/seed.json').is_file())
            subprocess.run([sys.executable,str(scripts/'judge.py'),'--model','mock','--experiment',str(exp)],env=env,check=True,capture_output=True)
            batch=next((exp/'judgments').iterdir())
            out=json.loads(subprocess.run([sys.executable,str(scripts/'analyze.py'),'--batch',str(batch)],env=env,check=True,capture_output=True,text=True).stdout)
            self.assertEqual(out['workspace_checks']['plugin']['artifacts_valid'],1)
            self.assertEqual(out['workspace_checks']['baseline']['scores']['recall']['mean'],1.0)
            # The scorer gets the task's answer key; the run's working folder never sees it. Run time is reported.
            self.assertEqual(out['workspace_checks']['plugin']['scores']['key_seen']['mean'],1)
            self.assertEqual(out['workspace_checks']['plugin']['scores']['key_leaked']['mean'],0)
            self.assertIn('minutes',out['workspace_checks']['plugin']['scores'])
            self.assertEqual(out['pair_counts_by_condition']['plugin']['complete_pairs'],1)  # the mock judge now answers, so pairs are graded
            cases=tmp/'routing.json'
            cases.write_text(json.dumps([{'id':'react','prompt':'React bug?','expected':None},{'id':'copy','prompt':'Tighten copy','expected':'pm-toolkit:copy-reviewer'},
                                         {'id':'future','prompt':'Audit','expected':'pm-toolkit:digital-audit','lookalikes':['seo:seo-audit']}]))
            out=subprocess.run([sys.executable,str(scripts/'route.py'),'--model','mock','--cases',str(cases),'--output-root',str(tmp/'route')],env=env,check=True,capture_output=True,text=True).stdout
            summary=json.loads(out[out.index('{'):])
            self.assertEqual(summary['cases_skipped'],['future'])
            self.assertEqual(summary['outcomes'],{'false_trigger':1,'missed':1})
            self.assertEqual(summary['errors'],{'(none) -> pm-toolkit:copy-reviewer':1,'pm-toolkit:copy-reviewer -> (none)':1})
            self.assertEqual(summary['false_triggers'],1)
            self.assertFalse(summary['by_expected_skill']['pm-toolkit:copy-reviewer']['meets_bar'])
    def test_gdpval_conversion_offline(self):
        spec=importlib.util.spec_from_file_location('import_gdpval',Path(__file__).parents[1]/'evals/import_gdpval.py')
        g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
        row={'task_id':'ABCDEF12-3456-7890-abcd-ef1234567890','sector':'S','occupation':'Project Management Specialists','prompt':'Plan it.',
             'reference_files':"['reference_files/x/plan input.xlsx']",'reference_file_urls':['https://example.invalid/plan.xlsx'],
             'deliverable_files':['deliverable_files/y/Plan.docx'],'rubric_json':json.dumps([{'score':2,'criterion':'Has a timeline'},{'score':1,'criterion':''}])}
        task,files=g.convert(row)
        task=e.validate_task(task)
        self.assertEqual(task['id'],'gdpval-abcdef123456');self.assertIsNone(task['skill']);self.assertTrue(task['near'])
        self.assertEqual(task['rubric'],['[2 pts] Has a timeline']);self.assertEqual(task['mode'],'workspace')
        self.assertIn('current folder',task['prompt']);self.assertEqual(files,[('reference_files/x/plan input.xlsx','https://example.invalid/plan.xlsx')])
        self.assertNotIn('Plan.docx',task['prompt'])
        with self.assertRaises(ValueError):g.convert({**row,'rubric_json':'[]'})
        with self.assertRaises(SystemExit):g.main(['--output',str(Path(__file__).parents[1]/'tmp-gdpval')])
    def test_office_text_extraction_degrades_gracefully(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'broken.docx';p.write_bytes(b'not a docx')
            self.assertTrue(e.extract_text(p).startswith('<.docx present'))
            try:import docx
            except ImportError:return
            doc=docx.Document();doc.add_paragraph('Roadmap phase one');doc.save(str(Path(d)/'ok.docx'))
            self.assertIn('Roadmap phase one',e.extract_text(Path(d)/'ok.docx'))
            self.assertIn('Roadmap phase one',e.snapshot_workspace(d)['ok.docx'])
    def test_run_jobs_parallel_and_errors(self):
        import threading,time
        active=[0];peak=[0];lock=threading.Lock();seen=[]
        def fn(j):
            with lock:active[0]+=1;peak[0]=max(peak[0],active[0])
            time.sleep(0.05);seen.append(j)
            with lock:active[0]-=1
        e.run_jobs(range(12),fn,4)
        self.assertEqual(sorted(seen),list(range(12)));self.assertGreater(peak[0],1);self.assertLessEqual(peak[0],4)
        seen.clear();e.run_jobs(range(5),fn,1);self.assertEqual(seen,list(range(5)))
        def boom(j):
            if j==3:raise ValueError('bad job')
        with self.assertRaises(ValueError):e.run_jobs(range(6),boom,3)
    def test_parallel_run_is_faster_and_complete(self):
        import os,subprocess,sys,time
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);binpath=root/'bin';binpath.mkdir()
            cli=binpath/'claude'
            cli.write_text('#!'+sys.executable+'\nimport sys,json,time\nif "--version" in sys.argv: print("mock");sys.exit()\ntime.sleep(0.4)\nprint(json.dumps({"type":"result","result":"ok","is_error":False}))\n')
            cli.chmod(0o755)
            tasks=[{'id':f't{i}','skill':None,'near':['x'],'prompt':'p','rubric':['r'],'critical':'c'} for i in range(6)]
            (root/'tasks.json').write_text(json.dumps(tasks))
            env=dict(os.environ,PATH=str(binpath)+os.pathsep+os.environ['PATH'],PYTHONDONTWRITEBYTECODE='1')
            scripts=Path(__file__).parents[1]/'evals'
            times={}
            for jobs in ['1','4']:
                start=time.monotonic()
                subprocess.run([sys.executable,str(scripts/'run.py'),'--model','mock','--tasks',str(root/'tasks.json'),'--reps','1','--jobs',jobs,'--output-root',str(root/('out'+jobs))],env=env,check=True,capture_output=True)
                times[jobs]=time.monotonic()-start
                exp=next((root/('out'+jobs)).iterdir())
                runs=sorted(p.name for p in (exp/'runs').iterdir())
                self.assertEqual(len(runs),12)
                self.assertTrue(all(json.loads((exp/'runs'/r).read_text())['valid'] for r in runs))
            self.assertLess(times['4'],times['1']*0.7)
    def test_symlink_snapshot_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'a').write_text('data');(p/'b').symlink_to(p/'a')
            with self.assertRaises(ValueError):e.files_digest(p)

    def test_run_until_skill_stops_at_first_skill_call(self):
        import sys,time
        with tempfile.TemporaryDirectory() as d:
            fake=Path(d)/'fake.py'
            skill={'type':'assistant','message':{'content':[{'type':'tool_use','name':'Skill','input':{'skill':'pm-toolkit:x'}}]}}
            fake.write_text('import json,sys,time\nprint(json.dumps({"type":"system"}),flush=True)\nprint(json.dumps(%r),flush=True)\ntime.sleep(30)\nprint("never")\n'%skill)
            started=time.monotonic()
            out,err,code,stopped=e.run_until_skill([sys.executable,str(fake)],d,60)
            self.assertTrue(stopped);self.assertEqual(code,0);self.assertNotIn('never',out);self.assertLess(time.monotonic()-started,20)
            plain=Path(d)/'plain.py';plain.write_text('import json\nprint(json.dumps({"type":"result","result":"hi"}))\n')
            out,err,code,stopped=e.run_until_skill([sys.executable,str(plain)],d,60)
            self.assertFalse(stopped);self.assertEqual(code,0);self.assertIn('result',out)

if __name__=='__main__':unittest.main()

class AuditScorecardTests(unittest.TestCase):
    def test_unsupported_money_and_process(self):
        import importlib.util,sys
        sys.path.insert(0,str(Path(__file__).parents[1]/'evals'))
        spec=importlib.util.spec_from_file_location('audit_scorecard',Path(__file__).parents[1]/'evals/audit_scorecard.py')
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        run={'stdout':'Radford one-day $2,999','workspace':{},'condition':'forced','seconds':120,'cost_usd':0.2,
             'calls':[{'name':'Bash','input':{'command':'python3 scripts/render_check.py https://www.ptcdriving.com/ ; curl https://www.radfordracingschool.com/ ; cat packs/playbooks/conversion-audit.md'}},
                      {'name':'Read','input':{'file_path':'/x/index.html-desktop-first-screen.png'}}]}
        self.assertEqual(m.unsupported_money('Radford is $2,999 and we guess $5,000.',run),['$5,000'])
        p=m.process(run,['ptcdriving.com'])
        self.assertTrue(p['skill'] and p['playbook'] and p['render']);self.assertEqual(p['first_screen'],1)
        # No tool results in the stream: the competitor was tried, not fetched.
        self.assertEqual((p['competitors'],p['competitors_tried']),(0,1))
        self.assertEqual(p['benchmark'],'fail')
        run['workspace']={'audit-worksheet.md':'## Pass 6. Benchmark\nSkip Barber (skipbarber.com), Mid-Ohio (midohio.com), Radford (radfordracingschool.com), 2026-11-23\n'}
        self.assertEqual(m.process(run,['ptcdriving.com'])['benchmark'],'pass')
        run['workspace']={'audit-worksheet.md':'## Pass 6. Benchmark\nNot done.\n'}
        self.assertEqual(m.process(run,['ptcdriving.com'])['benchmark'],'fail')
    def test_competitor_fetches_count_only_successes(self):
        import importlib.util,sys,json
        sys.path.insert(0,str(Path(__file__).parents[1]/'evals'))
        spec=importlib.util.spec_from_file_location('audit_scorecard',Path(__file__).parents[1]/'evals/audit_scorecard.py')
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        page='<html>'+'Small groups, all gear included. '*40+'</html>'
        calls=[('a','Bash',{'command':'curl -sL https://www.goodkayak.com/'},page,False),
               ('b','Bash',{'command':'curl -sL https://refused.com/'},'curl: (7) Failed to connect: Connection refused',True),
               ('c','Bash',{'command':'curl -sL https://blocked.com/'},'<html><title>403 Forbidden</title>'+'x'*600+'</html>',False),
               ('d','WebFetch',{'url':'https://fetched.org/tours','prompt':'prices'},page,False),
               ('e','WebFetch',{'url':'https://empty.org/'},'ok',False),
               ('f','Bash',{'command':'curl -s https://www.kayakclient.com/'},page,False)]
        stdout='\n'.join(json.dumps({'type':'user','message':{'content':[{'type':'tool_result','tool_use_id':i,'content':body,'is_error':err}]}})
                         for i,_,_,body,err in calls)
        run={'stdout':stdout,'workspace':{},'condition':'forced','calls':[{'id':i,'name':n,'input':inp} for i,n,inp,_,_ in calls]}
        tried,fetched=m.fetched_hosts(run)
        self.assertEqual(fetched,{'goodkayak.com','fetched.org','kayakclient.com'})
        self.assertEqual(len(tried),6)
        p=m.process(run,['kayakclient.com'])
        self.assertEqual((p['competitors'],p['competitors_tried']),(2,5))
        # capture.py's JSON is short; a saved, non-blocked screenshot is what shows the capture worked.
        run['calls'].append({'id':'g','name':'Bash','input':{'command':'python3 shared/scripts/capture.py https://www.capturedsite.com https://www.refusing.com'}})
        run['workspace']={'comp/capture/capturedsite.com-index-phone.png':'','comp/capture/refusing.com-index-phone-blocked.png':''}
        self.assertEqual(m.fetched_hosts(run)[1],{'goodkayak.com','fetched.org','kayakclient.com','capturedsite.com'})
    def test_expert_coverage_weights(self):
        import importlib.util,sys
        sys.path.insert(0,str(Path(__file__).parents[1]/'evals'))
        spec=importlib.util.spec_from_file_location('expert_grade',Path(__file__).parents[1]/'evals/expert_grade.py')
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        items=[{'id':'M1','weight':3},{'id':'M2'}]
        g=m.parse_grades('```json {"M1":{"verdict":"yes","quote":"x"},"M2":{"verdict":"no","quote":""}} ```',items)
        self.assertEqual(m.coverage(g,items)['weighted_yes'],0.75)
        self.assertIsNone(m.parse_grades('{"M1":{"verdict":"maybe"}}',items))


class AblateTests(unittest.TestCase):
    def load(self, name):
        import importlib.util,sys
        sys.path.insert(0,str(Path(__file__).parents[1]/'evals'))
        spec=importlib.util.spec_from_file_location(name,Path(__file__).parents[1]/f'evals/{name}.py')
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

    def test_bar_slice_and_cache_key(self):
        m=self.load('ablate')
        ok,detail=m.evaluate_bar({'expert':{'min_delta':-0.05},'unsupported':{'max':0}},{'expert':0.73},{'expert':0.70,'unsupported':0})
        self.assertTrue(ok);self.assertEqual(detail['expert']['baseline'],0.73)
        ok,detail=m.evaluate_bar({'expert':{'min_delta':-0.05},'recall':{'min_delta':-0.05}},{'expert':0.73,'recall':0.8},{'expert':0.60})
        self.assertFalse(ok);self.assertFalse(detail['expert']['pass']);self.assertEqual(detail['recall']['why'],'not measured')
        self.assertEqual(m.plan_slice(8,1.45,6.0),4);self.assertEqual(m.plan_slice(8,0.5,100),8);self.assertEqual(m.plan_slice(3,1,0.5),0)
        with tempfile.TemporaryDirectory() as d:
            skill=Path(d)/'skill';skill.mkdir();(skill/'SKILL.md').write_text('a')
            task={'id':'t','prompt':'p'}
            k1=m.cache_key(skill,task,'model','cli 1');self.assertEqual(k1,m.cache_key(skill,task,'model','cli 1'))
            (skill/'SKILL.md').write_text('b')
            self.assertNotEqual(k1,m.cache_key(skill,task,'model','cli 1'))
            self.assertNotEqual(m.cache_key(skill,task,'model','cli 1'),m.cache_key(skill,task,'other','cli 1'))

    def test_dry_run_scores_imported_runs_without_model_calls(self):
        m=self.load('ablate')
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            tasks=d/'tasks.json';tasks.write_text(json.dumps([{'id':'audit','skill':'digital-audit','prompt':'p','rubric':['r'],'critical':'c'}]))
            def experiment(name,experts):
                e=d/name;(e/'runs').mkdir(parents=True);(e/'expert').mkdir()
                for i,x in enumerate(experts):
                    (e/'runs'/f'audit__forced__{i}.json').write_text(json.dumps({'valid':True,'condition':'forced','calls':[],'workspace':{},'score':{'recall':0.8}}))
                    (e/'expert'/f'audit__forced__{i}.json').write_text(json.dumps({'coverage':{'weighted_yes':x,'yes':1}}))
                return str(e)
            spec={'skill':'digital-audit','model':'m','grade_model':'g','baseline':'base',
                  'arms':{'base':{'import':[experiment('a',[0.8,0.6])]},'cut':{'import':[experiment('b',[0.4,0.6])]}},
                  'tasks':[{'file':str(tasks),'id':'audit','reps':2}],
                  'bar':{'audit':{'expert':{'min_delta':-0.05},'recall':{'min_delta':-0.05}}}}
            sp=d/'spec.json';sp.write_text(json.dumps(spec))
            import io,contextlib
            with contextlib.redirect_stdout(io.StringIO()):m.main([str(sp),'--store',str(d/'store'),'--dry-run'])
            out=json.loads((d/'store'/'verdicts'/'spec.json').read_text())
            self.assertEqual(out['spent_usd'],0.0);self.assertEqual(out['summary']['base/audit']['expert'],0.7)
            self.assertEqual(out['summary']['cut/audit']['expert'],0.5)
            self.assertFalse(out['verdicts']['cut']['pass']);self.assertTrue(out['verdicts']['cut']['tasks']['audit']['measures']['recall']['pass'])

    def test_netcheck_two_failures_means_down(self):
        m=self.load('netcheck')
        sites=('a','b','c','d','e')
        self.assertTrue(m.check(lambda u:(u!='a','x'),sites)['ok'])
        down=m.check(lambda u:(u not in('a','b'),'x'),sites)
        self.assertFalse(down['ok']);self.assertEqual(down['failed'],2)
        def boom(u):raise OSError('proxy refused')
        self.assertFalse(m.check(boom,sites)['ok'])


class PruneScanTests(unittest.TestCase):
    def test_finds_unlinked_restated_and_shared(self):
        import importlib.util,sys
        sys.path.insert(0,str(Path(__file__).parents[1]/'evals'))
        spec=importlib.util.spec_from_file_location('prune_scan',Path(__file__).parents[1]/'evals/prune_scan.py')
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        log='- **Log the run.** In a client repository, finish by recording the run with the outcome and every file you wrote, then add the rating when the owner reviews it.'
        guide='Buyers compare offers by who each is for, the length, the price, what is included and the next date before they book anything at all.'
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'packs').mkdir();(root/'packs/guide.md').write_text('# Guide\n\n'+guide+'\n')
            for i,name in enumerate(['alpha','beta','gamma']):
                sk=root/'source'/name;(sk/'references').mkdir(parents=True)
                extra=f'## Choosing\n{guide}\n\nRead [the guide](packs/guide.md).\n\n' if name=='alpha' else ''
                (sk/'SKILL.md').write_text(f'---\nname: {name}\n---\n# {name}\n\n{extra}## Rules\n- Something only {name} does with its own words here.\n{log}\n')
            (root/'source/alpha/references/orphan.md').write_text('Nobody links here.')
            (root/'source/alpha/references/used.md').write_text('Linked.')
            (root/'source/alpha/SKILL.md').write_text((root/'source/alpha/SKILL.md').read_text()+'\nSee references/used.md.\n')
            kinds={(f['kind'],f.get('skill'),f.get('file') or f.get('in') or tuple(f.get('skills',[]))) for f in m.scan(root)}
            self.assertIn(('unlinked','alpha','source/alpha/references/orphan.md'),kinds)
            self.assertNotIn(('unlinked','alpha','source/alpha/references/used.md'),kinds)
            self.assertTrue(any(k[0]=='restated' and k[1]=='alpha' and k[2]=='packs/guide.md' for k in kinds))
            self.assertIn(('shared',None,('alpha','beta','gamma')),kinds)


class AblateBarRuleTests(unittest.TestCase):
    def test_max_delta_min_and_field_extremes(self):
        import importlib.util,sys
        sys.path.insert(0,str(Path(__file__).parents[1]/'evals'))
        spec=importlib.util.spec_from_file_location('ablate',Path(__file__).parents[1]/'evals/ablate.py')
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        ok,d=m.evaluate_bar({'unsupported_numbers':{'max_delta':0},'prototype_check_pass_min':{'min':1},'entry_first_words_max':{'max':45}},
                            {'unsupported_numbers':1.0},{'unsupported_numbers':1.0,'prototype_check_pass_min':1,'entry_first_words_max':44})
        self.assertTrue(ok)
        ok,d=m.evaluate_bar({'unsupported_numbers':{'max_delta':0}},{'unsupported_numbers':1.0},{'unsupported_numbers':1.5})
        self.assertFalse(ok)
        out=m.means([{'entry_first_words':40},{'entry_first_words':48}],('entry_first_words',))
        self.assertEqual((out['entry_first_words'],out['entry_first_words_max'],out['entry_first_words_min']),(44,48,40))


class AblateEarlyStopTests(unittest.TestCase):
    def load(self):
        import importlib.util,sys
        sys.path.insert(0,str(Path(__file__).parents[1]/'evals'))
        spec=importlib.util.spec_from_file_location('ablate',Path(__file__).parents[1]/'evals/ablate.py')
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

    def test_call(self):
        m=self.load()
        rows=lambda xs,f='expert':[{f:x} for x in xs]
        bar={'expert':{'min_delta':-0.05}}
        # Clear drop, clear hold, and too close to call.
        self.assertEqual(m.call(bar,rows([0.8,0.8,0.7]),rows([0.2,0.3,0.2]),{'expert':0.767},{'expert':0.233}),'fail')
        self.assertEqual(m.call(bar,rows([0.5,0.5,0.6]),rows([0.9,0.9,0.8]),{'expert':0.533},{'expert':0.867}),'pass')
        self.assertEqual(m.call(bar,rows([0.2,0.8]),rows([0.4,0.6]),{'expert':0.5},{'expert':0.5}),'unclear')
        # Two identical runs per arm are not enough to call.
        self.assertEqual(m.call(bar,rows([0.8,0.8]),rows([0.2,0.2]),{'expert':0.8},{'expert':0.2}),'unclear')
        # A sum or worst run past its limit fails at once; under the limit it stays open.
        self.assertEqual(m.call({'unsupported':{'max':0}},[],rows([0,1],'unsupported'),{},{'unsupported':1}),'fail')
        self.assertEqual(m.call({'unsupported':{'max':0}},[],rows([0,0],'unsupported'),{},{'unsupported':0}),'unclear')
        self.assertEqual(m.call({'w_max':{'max':45}},[],rows([30,50],'w'),{},{'w_max':50}),'fail')
        # One failing measure decides; a missing measure keeps it open.
        both={'expert':{'min_delta':-0.05},'recall':{'min_delta':-0.05}}
        self.assertEqual(m.call(both,rows([0.8,0.8,0.7]),rows([0.2,0.3,0.2]),{'expert':0.767},{'expert':0.233}),'fail')
        self.assertEqual(m.call(both,rows([0.5,0.5,0.6]),rows([0.9,0.9,0.8]),{'expert':0.533},{'expert':0.867}),'unclear')

    def test_clear_fail_stops_and_unclear_arm_runs_on(self):
        m=self.load()
        import io,contextlib,subprocess as sp
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            plugin=d/'plugin';(plugin/'skills'/'s').mkdir(parents=True);(plugin/'skills'/'s'/'SKILL.md').write_text('x\n')
            for name,text in (('bad','bad'),('close','close')):
                (d/f'{name}.patch').write_text(f'--- a/SKILL.md\n+++ b/SKILL.md\n@@ -1 +1 @@\n-x\n+{text}\n')
            tasks=d/'tasks.json';tasks.write_text(json.dumps([{'id':'t','skill':'s','prompt':'p','rubric':['r'],'critical':'c'}]))
            scores={'base':[0.8,0.7,0.8,0.7],'bad':[0.1,0.2],'close':[0.8,0.6,0.7,0.8]}
            calls=[];real=sp.run
            def fake(cmd,**kw):
                if not(isinstance(cmd,list) and str(cmd[1]).endswith('run.py')):return real(cmd,**kw)
                plug=Path(cmd[cmd.index('--plugin')+1]).name;n=int(cmd[cmd.index('--reps')+1])
                arm='base' if plug=='base' else plug
                done=len(calls_for:=[c for c in calls if c[0]==arm]);calls.append((arm,n))
                prior=sum(c[1] for c in calls_for)
                e=d/f'exp-{len(calls)}';(e/'runs').mkdir(parents=True)
                for i in range(n):
                    (e/'runs'/f't__forced__{i}.json').write_text(json.dumps({'valid':True,'condition':'forced','calls':[],
                        'workspace':{},'cost_usd':0.1,'score':{'k':scores[arm][prior+i]}}))
                return sp.CompletedProcess(cmd,0,stdout=f'{e}\n',stderr='')
            spec={'skill':'s','model':'m','grade_model':'g','plugin':str(plugin),'baseline':'base',
                  'arms':{'base':{'patches':[]},'bad':{'patches':[str(d/'bad.patch')]},'close':{'patches':[str(d/'close.patch')]}},
                  'tasks':[{'file':str(tasks),'id':'t','reps':4}],'score_fields':['k'],
                  'bar':{'t':{'k':{'min_delta':-0.1}}}}
            sp_file=d/'spec.json';sp_file.write_text(json.dumps(spec))
            orig_check=m.subprocess.check_output
            m.subprocess.run=fake;m.subprocess.check_output=lambda *x,**k:'cli 1'
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    m.main([str(sp_file),'--store',str(d/'store'),'--budget','100','--skip-netcheck','--jobs','6'])
            finally:
                m.subprocess.run=real;m.subprocess.check_output=orig_check
            out=json.loads((d/'store'/'verdicts'/'spec.json').read_text())
            self.assertEqual(out['early_stop'],{'bad':'fail','close':'unclear'})
            self.assertEqual(sorted(calls),[('bad',2),('base',2),('base',2),('close',2),('close',2)])
            self.assertEqual(out['summary']['bad/t']['runs'],2);self.assertEqual(out['summary']['close/t']['runs'],4)
            self.assertFalse(out['verdicts']['bad']['pass']);self.assertEqual(out['verdicts']['bad']['stopped_early'],'fail')
            self.assertTrue(out['verdicts']['close']['pass']);self.assertNotIn('stopped_early',out['verdicts']['close'])
            self.assertEqual(out['pending'],[])
