// Native vertices and triangle IDs from the same physical state as the river.
// Cell spans index geometry for every location, including the sea floor.
function nativeIndex(A,idx,n){
  const V=A.nativeXYZ, F=A.nativeTri, cells=n*n;
  const box=new Uint32Array(cells);
  const counts=new Uint32Array(cells);
  function visit(emit){
    for(let f=0;f<F.length;f+=3){
      const i=3*F[f], j=3*F[f+1], k=3*F[f+2];
      const x0=Math.max(0,Math.floor(Math.min(V[i],V[j],V[k])/20));
      const x1=Math.min(n-1,Math.floor(Math.max(V[i],V[j],V[k])/20));
      const y0=Math.max(0,Math.floor(Math.min(V[i+1],V[j+1],V[k+1])/20));
      const y1=Math.min(n-1,Math.floor(Math.max(V[i+1],V[j+1],V[k+1])/20));
      for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++)emit(y*n+x,f);
    }
  }
  visit(i=>counts[i]++);
  const comb=new Float32Array(4*cells);
  let size=0,maxBucket=0;
  for(let i=0;i<cells;i++){
    if(!counts[i])throw Error('Uncovered native mesh tile '+i);
    box[i]=size;
    comb[4*i+0]=idx[2*i]; comb[4*i+1]=idx[2*i+1];
    comb[4*i+2]=size; comb[4*i+3]=counts[i];
    size+=counts[i];maxBucket=Math.max(maxBucket,counts[i]);
    counts[i]=0;
  }
  if(size>=16777216)throw Error('Native spans require extended addressing');
  const first=Math.ceil(size/4),width=2048,rows=Math.ceil((first+F.length)/width);
  if(rows>gl.getParameter(gl.MAX_TEXTURE_SIZE))throw Error('Native surface exceeds texture capacity');
  const data=new Float32Array(4*width*rows);
  visit((i,f)=>{data[box[i]+counts[i]++]=first+f;});
  for(let i=0;i<F.length;i++){
    const pos=3*F[i],r=4*(first+i);
    data[r]=V[pos];data[r+1]=V[pos+1];data[r+2]=V[pos+2];
  }
  T.faces=tex(0,gl.RGBA32F,width,rows,gl.RGBA,gl.FLOAT,data,false);
  T.spans=tex(0,gl.RGBA32F,n,n,gl.RGBA,gl.FLOAT,comb,false);
  D.nativeProfile={triangles:F.length/3,vertices:V.length/3,maxBucket,size,rows,
    additionalTextureBytes:data.byteLength+comb.byteLength-idx.byteLength};
  if(gl.getError()!==gl.NO_ERROR)throw Error('Native surface upload failed');
}
