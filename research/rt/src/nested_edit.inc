            // One record per traversal. A malformed record aborts emission.
            assert_eq!(mode,"local");
            assert_eq!(env::var("STUDY_STABLE_INPUTS").as_deref(),Ok("checked"));
            let fields=line.split_whitespace()
                .map(|x|x.parse::<u32>().unwrap()).collect::<Vec<_>>();
            let (base,inner)=fields.split_at(9);
            let [dup,red,bc,src,phi,guard,bit,clear,last]:[u32;9]=base.try_into().unwrap();
            assert!(inner.len()>=2 && inner.len()%2==0);
            for pair in inner.chunks_exact(2) {
                let (id,input)=(pair[0],pair[1]);
                assert!(seen.insert(id));
                let Op::Call(f,args)=&self.insts[id as usize].op else {panic!("expected nested first")};
                assert_eq!(&self.funcs[*f as usize].name,"dx.op.waveReadLaneFirst.i32");
                assert_eq!(args[1],V::Inst(input));
                let zero=self.i32(0);
                self.insts[id as usize].op=Op::Bin(Bin::Or,V::Inst(input),zero);
                eprintln!("nested {red} {id} {input}");
            }
