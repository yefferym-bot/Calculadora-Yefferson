package com.yefferson.calculadora.autolab;
import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.os.Bundle;
import com.yefferson.calculadora.data.db.DocumentCodec;
import com.yefferson.calculadora.data.db.FarmRepository;
import org.json.JSONArray;
import org.json.JSONObject;

/** Installed only as a disposable test APK, never in the release package. */
public final class UpgradeProbe extends Instrumentation {
    private String mode; private int expectedVersion;
    @Override public void onCreate(Bundle arguments) {
        super.onCreate(arguments); mode=arguments.getString("mode",""); expectedVersion=Integer.parseInt(arguments.getString("expectedVersion","-1")); start();
    }
    private static void check(boolean ok,String message) {
        if(!ok)throw new IllegalStateException(message);
    }
    @Override public void onStart() {
        Bundle result=new Bundle(); FarmRepository repo=null;
        try {
            Context ctx=getTargetContext();
            check("com.yefferson.calculadora".equals(ctx.getPackageName()),"wrong target");
            repo=new FarmRepository(ctx);
            int version=ctx.getPackageManager().getPackageInfo(ctx.getPackageName(),0).versionCode;
            JSONObject lot=new JSONObject("{id:'LAB-LOT',code:'LAB-LOT',stage:'Engorde',date:'2021-01-01',initialN:1000,initialWeight:100,n:997,w:110,m:3,discarded:0,targetWeight:250,history:[]}");
            JSONObject water=new JSONObject().put("id","LAB-WATER").put("date","2021-01-02").put("lotId","LAB-LOT").put("params",new JSONObject().put("oxygen",new JSONObject().put("value",6.5)));
            JSONObject fixture=new JSONObject().put(DocumentCodec.LOTS,new JSONArray().put(lot).toString()).put(DocumentCodec.WATER,new JSONArray().put(water).toString()).put("activities","[]").put("truchapp_menu_reduce_motion_v1","1");
            if ("seed".equals(mode)) {
                check(version==expectedVersion&&!repo.ready(),"not clean old fixture");
                repo.bootstrap(fixture,new JSONObject());
                JSONObject snapshot=repo.snapshot();
                check(ctx.getSharedPreferences("autolab_upgrade",Context.MODE_PRIVATE).edit().putString("snapshot_sha256",DocumentCodec.hash(snapshot.toString())).putLong("revision",repo.health().getLong("revision")).putString("marker","synthetic-only").commit(),"fixture receipt failed");
            } else if ("verify".equals(mode)) {
                check(version==expectedVersion&&repo.ready(),"updated app did not retain store");
                android.content.SharedPreferences prefs=ctx.getSharedPreferences("autolab_upgrade",Context.MODE_PRIVATE);
                check("synthetic-only".equals(prefs.getString("marker","")),"preferences lost");
                check(DocumentCodec.hash(repo.snapshot().toString()).equals(prefs.getString("snapshot_sha256","")),"database snapshot changed");
                check(repo.health().getLong("revision")==prefs.getLong("revision",-1),"revision changed");
            } else throw new IllegalArgumentException("invalid mode");
            repo.verify();
            JSONObject health=repo.health();
            check(health.getLong("lots")==1&&health.getLong("water")==1,"wrong counts");
            JSONObject stored=new JSONArray(repo.read(DocumentCodec.LOTS,"[]")).getJSONObject(0);
            check("LAB-LOT".equals(stored.getString("id"))&&stored.getInt("n")==997&&stored.getInt("m")==3,"lot values changed");
            JSONObject measured=new JSONArray(repo.read(DocumentCodec.WATER,"[]")).getJSONObject(0);
            check("LAB-WATER".equals(measured.getString("id"))&&measured.getJSONObject("params").getJSONObject("oxygen").getDouble("value")==6.5,"water measurement changed");
            check("1".equals(repo.read("truchapp_menu_reduce_motion_v1","")),"scalar preference lost");
            result.putString("stream","\nSTAGE11_PASS "+mode+" version="+version+" lots=1 water=1 fish=997 mortality=3 oxygen=6.5 snapshot="+DocumentCodec.hash(repo.snapshot().toString())+"\n");
            repo.database().close();repo=null; finish(Activity.RESULT_OK,result);
        } catch(Throwable ex) {
            result.putString("stream","\nSTAGE11_FAIL "+ex.toString()+"\n");
            if(repo!=null)try{repo.database().close();}catch(Throwable ignored){}
            finish(Activity.RESULT_CANCELED,result);
        }
    }
}
