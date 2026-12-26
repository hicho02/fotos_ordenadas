from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from PIL import Image


def test(m):
    from datetime import date
    for name in ('IMG-20240229-WA0001.jpg','VID_20240229_235959.mp4','29-02-2024.mov','2024.02.29.png','20240229235959.jpg'):
        assert m.filename_date(Path(name)).date()==date(2024,2,29),name
    for name in ('20230229.jpg','123202402291.jpg','20240101_20250202.jpg','sin.jpg'):
        assert m.filename_date(Path(name)) is None,name
    with TemporaryDirectory() as temp:
        src=Path(temp).resolve(); other=src/'Otros'; other.mkdir(); stop=Event()
        pic=Image.new('RGB',(16,16)); ex=Image.Exif(); ex[34665]={36867:'2019:09:01 01:02:03'}
        pic.save(other/'IMG_20240229.jpg'); pic.save(src/'IMG_20240229.jpg',exif=ex); pic.save(other/'sin.jpg')
        for names,expected in ((True,2),(False,1),(False,0),(True,1)):
            rows,errors=m.scan(src,src,stop,lambda x:None,1,names)
            assert len(rows)==3 and not errors
            moves=m.pending(rows,m.plans(rows,src)[4][0],src)
            assert len(moves)==expected,moves
            if moves: assert m.organize(moves,src,stop,lambda x:None)[:2]==(expected,[])
            assert (src/'2019/03 Septiembre-Diciembre/IMG_20240229.jpg').exists()
            assert ((src/'2024/01 Enero-Abril' if names else other)/'IMG_20240229.jpg').exists()
            assert len(list(src.rglob('*.jpg')))==3
    for month in range(1,13):
        day=date(2025,month,1)
        assert m.period(day,1)==Path('2025',f'{month:02d} {m.MONTHS[month-1]}')
        assert m.period(day,4)==Path('2025',m.BLOCKS[(month-1)//4])
        assert m.period(day,6)==Path('2025','01 Enero-Junio' if month<=6 else '02 Julio-Diciembre')
        assert m.period(day,12)==Path('2025')
        assert m.period(day,3)==Path('2025',('01 Enero-Marzo','02 Abril-Junio','03 Julio-Septiembre','04 Octubre-Diciembre')[(month-1)//3])
    with TemporaryDirectory() as temp:
        dst=Path(temp).resolve(); (dst/'2025'/'01 Enero-Marzo').mkdir(parents=True)
        sample=[(None,m.period(date(2025,i,1),1),None) for i in range(1,13)] + [(None,Path('Otros'),None)]
        options=m.plans(sample,dst)
        assert [len(options[i][2]) for i in (1,3,4,6,12)]==[13,4,4,3,1]
        assert options[3][1][Path('2025/01 Enero-Marzo')]==3
    for mode, folder in [(1,'07 Julio'),(3,'03 Julio-Septiembre'),(4,'02 Mayo-Agosto'),(6,'02 Julio-Diciembre'),(12,'')]:
        with TemporaryDirectory() as temp:
            src=Path(temp).resolve(); dst=src/'Salida'; stop=Event()
            pic=Image.new('RGB',(16,16)); ex=Image.Exif(); ex[34665]={36867:'2020:07:01 01:02:03'}
            pic.save(src/'julio.jpg',exif=ex); pic.save(src/'sin.jpg')
            rows,errors=m.scan(src,dst,stop,lambda x:None,mode)
            assert not errors and m.organize(rows,dst,stop,lambda x:None)[:2]==(2,[])
            assert (dst/'2020'/folder/'julio.jpg').is_file() and (dst/'Otros/sin.jpg').is_file()
    with TemporaryDirectory() as temp:
        src = Path(temp).resolve(); dst = src/'Salida'; sub = src/'Año'/'Viaje'; sub.mkdir(parents=True)
        pic = Image.new('RGB',(20,20),'blue')
        cases = [('a.jpg',1),('b.heic',4),('a.jpeg',5),('c.png',8),('d.webp',9),('e.tiff',12)]
        for name, month in cases:
            ex=Image.Exif(); ex[34665]={36867:f'2023:{month:02d}:01 15:30:00'}
            pic.save(sub/name,exif=ex.tobytes())
        ex=Image.Exif(); ex[306]='2024:11:01 10:00:00'
        pic.save(src/'foto.jpg',exif=ex); pic.save(sub/'foto.jpg')
        (src/'nota.txt').write_text('nota'); (src/'mal.jpg').write_bytes(b'bad')
        (dst/'Otros').mkdir(parents=True); (dst/'Otros'/'foto.jpg').write_bytes(b'existente')
        stop=Event(); report=lambda text:None
        rows,errors=m.scan(src,dst,stop,report)
        assert len(rows)==8 and len(errors)==1, (rows,errors)
        originals={p:p.read_bytes() for p,_,_ in rows}
        done,errors,log=m.organize(rows,dst,stop,report)
        assert done==8 and not errors and log.is_file(), errors
        for name,month in cases:
            assert (dst/'2023'/m.BLOCKS[(month-1)//4]/name).read_bytes()==originals[sub/name], name
        assert (dst/'Otros'/'foto.jpg').read_bytes()==b'existente'
        assert len(list((dst/'Otros').glob('*.jpg')))==3
        assert all(not p.exists() for p in originals) and (src/'nota.txt').is_file()
        assert not m.scan(src,dst,stop,report)[0]
        pic.save(src/'cambio.jpg'); rows,_=m.scan(src,dst,stop,report); (src/'cambio.jpg').write_bytes(b'changed')
        assert m.organize(rows,dst,stop,report)[0]==0 and (src/'cambio.jpg').exists()
        stop.set(); assert not m.scan(src,dst,stop,report)[0]
    import av
    with TemporaryDirectory() as temp:
        src=Path(temp).resolve(); dst=src/'Destino'; sub=src/'Viaje'; sub.mkdir()
        cases = [('uno.MOV', {'com.apple.quicktime.creationdate':'2024-04-30T23:00:00-0600', 'creation_time':'2024-05-01T05:00:00Z'}, Path('2024',m.BLOCKS[0])),
                 ('dos.mp4', {'creation_time':'2022-09-01T11:00:00Z'}, Path('2022',m.BLOCKS[2])),
                 ('tres.MP4', {}, Path('Otros'))]
        for name, tags, rel in cases:
            with av.open(str(sub/name), 'w', options={'movflags':'use_metadata_tags'} if name.endswith('.MOV') else {}) as video:
                video.metadata.update(tags)
                stream=video.add_stream('mpeg4',rate=1); stream.cctx.width=stream.cctx.height=32
                frame=av.VideoFrame(32,32,'yuv420p')
                for plane in frame.planes: plane.update(bytes(plane.buffer_size))
                video.mux(stream.encode(frame)); video.mux(stream.encode())
        (src/'roto.mov').write_bytes(b'bad')
        stop=Event(); rows,errors=m.scan(src,dst,stop,report)
        assert len(rows)==3 and len(errors)==1,(rows,errors)
        for mode, folder in [(1,'04 Abril'),(4,'01 Enero-Abril'),(6,'01 Enero-Junio'),(12,'')]:
            assert m.category(sub/'uno.MOV',mode)==Path('2024',folder)
            assert m.category(sub/'tres.MP4',mode)==Path('Otros')
        saved={p.name:p.read_bytes() for p,_,_ in rows}
        assert m.organize(rows,dst,stop,report)[:2]==(3,[])
        for name,_,rel in cases:
            assert (dst/rel/name).read_bytes()==saved[name] and not (sub/name).exists()
        assert (src/'roto.mov').exists()
    with TemporaryDirectory() as temp:
        src=Path(temp).resolve(); dst=src/'Salida'; dst.mkdir(); stop=Event()
        for i in range(90): pic.save(src/f'{i}.jpg')
        rows,errors=m.scan(src,dst,stop,report)
        assert len(rows)==90 and not errors
        p,_,sig=rows[0]; (dst/p.name).write_bytes(b'original')
        moved=m.transfer(p,dst,sig)
        assert m.signature(moved)[:2]==sig[:2] and not p.exists()
        assert (dst/p.name).read_bytes()==b'original'
        p,_,sig=rows[1]; data=p.read_bytes()
        old=m.direct_move
        try:
            m.direct_move=lambda *args:False
            copied=m.transfer(p,dst,sig)
            assert not p.exists() and copied.read_bytes()==data and m.signature(copied)[:2]!=sig[:2]
            p,_,sig=rows[2]; original_digest=m.hashlib.file_digest
            try:
                m.hashlib.file_digest=lambda *args:m.hashlib.sha256(b'incorrecto')
                try: m.transfer(p,dst,sig)
                except OSError: pass
                else: raise AssertionError('Copia incorrecta aceptada')
                assert p.exists() and not (dst/p.name).exists()
            finally: m.hashlib.file_digest=original_digest
        finally: m.direct_move=old
    if __name__=='__main__': print('OK: fotos, videos, periodos, lotes paralelos, movimiento directo, colisiones, copia verificada, fallo SHA-256 y cancelacion')

if __name__=='__main__':
    import fotos
    test(fotos)
