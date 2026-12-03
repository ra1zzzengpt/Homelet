package local.monochrome.widget;
import android.content.Context;
import android.net.Uri;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;
public class PhotoTest {
    static int checks;
    static void check(boolean value) {checks++;if(!value)throw new AssertionError("Photo check "+checks);}
    public static void main(String[] args) throws Exception {
        check(PhotoRotation.index(0,-1,3)==2);check(PhotoRotation.index(2,1,3)==0);
        check(PhotoRotation.index(8,0,3)==2);check(PhotoRotation.index(0,-1,0)==0);
        check(PhotoRotation.index(Integer.MAX_VALUE,1,3)>=0);
        check(!PhotoRotation.due(10000,0,0));check(!PhotoRotation.due(999,0,1000));
        check(PhotoRotation.due(1000,0,1000));check(PhotoRotation.due(0,1000,1000));
        check(PhotoRotation.interval(0)==0);check(PhotoRotation.interval(1)==900000);
        check(PhotoRotation.interval(Integer.MAX_VALUE)==604800000);
        Path temp=Paths.get(args[0]);Context context=new Context(temp.toFile());
        Path source=temp.resolve("original.png");
        javax.imageio.ImageIO.write(new java.awt.image.BufferedImage(3,2,java.awt.image.BufferedImage.TYPE_INT_RGB),"png",source.toFile());
        byte[] bytes=Files.readAllBytes(source);
        PhotoStore.add(context,new Uri(source.toString()));PhotoStore.add(context,new Uri(source.toString()));
        List<File> files=PhotoStore.files(context);check(files.size()==2);check(!files.get(0).equals(files.get(1)));
        check(Arrays.equals(bytes,Files.readAllBytes(files.get(0).toPath())));
        check(PhotoStore.find(context,"../original.png")==null);
        Files.write(temp.resolve("bad.png"),new byte[]{1,2,3});
        try{PhotoStore.add(context,new Uri(temp.resolve("bad.png").toString()));throw new AssertionError();}catch(IOException expected){}
        check(PhotoStore.files(context).size()==2);
        check(PhotoStore.directory(context).listFiles().length==2); // failed import leaves no partial file
        Files.delete(source);check(files.get(0).isFile()); // independent private copies
        File archive=temp.resolve("archive.zip").toFile();PhotoStore.export(context,new Uri(archive.toString()));
        try(ZipFile zip=new ZipFile(archive)){check(zip.size()==2);for(File file:files){ZipEntry entry=zip.getEntry(file.getName());check(entry!=null);ByteArrayOutputStream out=new ByteArrayOutputStream();try(InputStream in=zip.getInputStream(entry)){byte[] b=new byte[1024];int n;while((n=in.read(b))!=-1)out.write(b,0,n);}check(Arrays.equals(bytes,out.toByteArray()));}}
        for(File f:files)f.delete();
        try{PhotoStore.export(context,new Uri(temp.resolve("empty.zip").toString()));throw new AssertionError();}catch(IOException expected){}
        check(!Files.exists(temp.resolve("empty.zip")));
        System.out.println("PhotoTest: "+checks+" checks passed (rotation, private copies, invalid import cleanup, original ZIP bytes)");
    }
}
