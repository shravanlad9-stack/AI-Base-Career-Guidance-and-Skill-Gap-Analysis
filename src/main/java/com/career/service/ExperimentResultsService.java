package com.career.service;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Service;
import java.io.BufferedReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;

/** Reads the repository's actual research artifacts without requiring Python or pandas. */
@Service
public class ExperimentResultsService {
    private final ObjectMapper json;
    public ExperimentResultsService(ObjectMapper json){this.json=json;}

    public Map<String,Object> dashboardSummary(){
        Map<String,Object> data=load();
        @SuppressWarnings("unchecked") List<Map<String,Object>> rows=(List<Map<String,Object>>)data.get("comparison_rows");
        @SuppressWarnings("unchecked") Map<String,Object> best=(Map<String,Object>)data.get("best_row");
        @SuppressWarnings("unchecked") Map<String,Object> log=(Map<String,Object>)data.get("log_data");
        if(rows.isEmpty()||best.isEmpty())return Map.of("has_results",false);
        return Map.of("has_results",true,"last_experiment",Objects.toString(log.getOrDefault("timestamp","N/A"),"N/A"),
                "best_model",Objects.toString(best.getOrDefault("model","N/A"),"N/A"),
                "best_f1",round(number(best.get("f1"))*100),"best_ndcg",round(number(best.get("ndcg_at_5"))*100));
    }

    public Map<String,Object> load(){
        Path root=Path.of("results").toAbsolutePath().normalize();
        Map<String,Object> data=new LinkedHashMap<>();
        Map<String,Object> log=readJson(root.resolve("experiment_log.json"));
        Map<String,Object> config=readJson(root.resolve("experiment_config.json"));
        Map<String,Object> finalResults=readJson(root.resolve("final_results.json"));
        List<Map<String,Object>> comparisons=readCsv(root.resolve("model_comparison.csv"));
        List<Map<String,Object>> history=readCsv(root.resolve("experiment_history.csv"));
        Map<String,Object> best=comparisons.stream().max(Comparator.comparingDouble((Map<String,Object> row)->number(row.get("f1")))
                .thenComparingDouble(row->number(row.get("ndcg_at_5")))).orElse(Map.of());
        Map<String,Object> improvements=improvements(comparisons);
        log.putIfAbsent("best_model",best.getOrDefault("model",""));
        data.put("has_results",!comparisons.isEmpty());data.put("log_data",log);data.put("comparison_rows",comparisons);
        data.put("best_row",best);data.put("config_data",config);data.put("final_results",finalResults);
        data.put("history_records",history);data.put("improvements",improvements);
        return data;
    }

    private Map<String,Object> readJson(Path path){try{if(Files.isRegularFile(path))return json.readValue(path.toFile(),new TypeReference<>(){});}catch(Exception ignored){}return new LinkedHashMap<>();}
    private List<Map<String,Object>> readCsv(Path path){
        if(!Files.isRegularFile(path))return List.of();
        try(BufferedReader reader=Files.newBufferedReader(path,StandardCharsets.UTF_8)){
            String head=reader.readLine();if(head==null)return List.of();List<String> columns=parse(head);List<Map<String,Object>> result=new ArrayList<>();String line;
            while((line=reader.readLine())!=null){List<String> values=parse(line);if(values.isEmpty())continue;Map<String,Object> row=new LinkedHashMap<>();for(int i=0;i<columns.size();i++){String v=i<values.size()?values.get(i):"";row.put(columns.get(i),numeric(v));}result.add(row);}return result;
        }catch(Exception ignored){return List.of();}
    }
    private List<String> parse(String line){List<String> fields=new ArrayList<>();StringBuilder value=new StringBuilder();boolean quoted=false;for(int i=0;i<line.length();i++){char c=line.charAt(i);if(c=='"'){if(quoted&&i+1<line.length()&&line.charAt(i+1)=='"'){value.append('"');i++;}else quoted=!quoted;}else if(c==','&&!quoted){fields.add(value.toString());value.setLength(0);}else value.append(c);}fields.add(value.toString());return fields;}
    private Object numeric(String value){try{return Double.valueOf(value);}catch(NumberFormatException ignored){return value;}}
    private Map<String,Object> improvements(List<Map<String,Object>> rows){Map<String,Map<String,Object>> byModel=new HashMap<>();for(Map<String,Object> row:rows)byModel.put(Objects.toString(row.get("model"),"").toLowerCase(Locale.ROOT),row);Map<String,Object> result=new LinkedHashMap<>();putImprovement(result,byModel,"tfidf","TF-IDF");putImprovement(result,byModel,"sbert","SBERT");return result;}
    private void putImprovement(Map<String,Object> result,Map<String,Map<String,Object>> rows,String key,String label){Map<String,Object> hybrid=rows.get("hybrid"),baseline=rows.get(key);if(hybrid==null||baseline==null)return;result.put("vs_"+key+"_f1",improvement(number(hybrid.get("f1")),number(baseline.get("f1"))));result.put("vs_"+key+"_ndcg",improvement(number(hybrid.get("ndcg_at_5")),number(baseline.get("ndcg_at_5"))));}
    private double improvement(double value,double baseline){return baseline<=0?0:round((value-baseline)/baseline*100);}
    private double number(Object value){if(value instanceof Number n)return n.doubleValue();try{return Double.parseDouble(Objects.toString(value,"0"));}catch(Exception e){return 0;}}
    private double round(double value){return Math.round(value*100.0)/100.0;}
}
