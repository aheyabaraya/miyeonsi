using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace MiyeonsiCollab
{
    [Serializable] public class Line { public string speaker; public string text; }
    [Serializable] public class Option { public string key; public string text; public Line[] reactions; }
    [Serializable] public class Draft { public string sceneID; public Line[] lines; public string prompt; public Option[] options; }
    [Serializable] public class FocusGroup { public string castID; public Line[] lines; }
    [Serializable] public class ConclusionGroup { public string castID; public string good; public string same; public string bad; }
    [Serializable] public class StringBox { public string value; }
    [Serializable] public class LineBox { public Line[] value; }
    [Serializable] public class OptionBox { public Option[] value; }
    [Serializable] public class NamedPath { public string backgroundID; public string labelKo; public string path; public string audioID; }
    [Serializable] public class Location { public string nameKo; public string spot; }
    [Serializable] public class Scene { public string sceneID; public string eventID; public string kind; public string date; public string clock; public string weather; public string timeOfDay; public Location location; public NamedPath background; public Draft lines; public FocusGroup[] focusGroups; public ConclusionGroup[] conclusionGroups; public string[] presentCastIDs; public int[] defaultAffection; public string bgmSelection; public string ambienceSelection; public float volume; }
    [Serializable] public class Timings { public int write; public int check; public int sync; public int play; public int total; }
    [Serializable] public class Result { public bool ok; public string[] codes; public string[] messages; public Timings timingsMs; public Scene[] scenes; public NamedPath[] backgrounds; public NamedPath[] audioAssets; public string[] allowedSpeakers; }

    public static class Bridge
    {
        public static string Root => Path.GetFullPath(Path.Combine(Application.dataPath, "../../.."));
        public static string Python => EditorPrefs.GetString("Miyeonsi.Python", "/usr/bin/env python3");
        public static Result Run(params string[] arguments)
        {
            var words = Python.Split(new[] {' '}, StringSplitOptions.RemoveEmptyEntries);
            var info = new ProcessStartInfo(words[0]);
            info.WorkingDirectory = Root;
            info.UseShellExecute = false;
            info.RedirectStandardOutput = true;
            info.RedirectStandardError = true;
            for (int i = 1; i < words.Length; i++) info.ArgumentList.Add(words[i]);
            info.ArgumentList.Add("-m"); info.ArgumentList.Add("db.tools.collab");
            foreach (var arg in arguments) info.ArgumentList.Add(arg);
            using (var process = Process.Start(info))
            {
                var json = process.StandardOutput.ReadToEnd();
                var error = process.StandardError.ReadToEnd();
                process.WaitForExit();
                if (String.IsNullOrWhiteSpace(json)) return new Result { ok = false, codes = new[] {"PROCESS"}, messages = new[] {error} };
                try { return JsonUtility.FromJson<Result>(json); }
                catch (Exception ex) { return new Result { ok = false, codes = new[] {"JSON"}, messages = new[] {ex.Message + ": " + json} }; }
            }
        }

        public static Result List() => Run("list");
        public static void ShowResult(Result result)
        {
            if (result == null) return;
            EditorGUILayout.HelpBox(String.Join("\n", result.messages ?? new string[0]) +
                (result.codes != null && result.codes.Length > 0 ? "\n" + String.Join(", ", result.codes) : "") +
                (result.timingsMs != null ? "\n저장 " + result.timingsMs.write + "ms · 검사 " + result.timingsMs.check +
                "ms · 반영 " + result.timingsMs.sync + "ms · 실행 " + result.timingsMs.play + "ms" : ""),
                result.ok ? MessageType.Info : MessageType.Error);
        }
        public static string[] SceneNames(Scene[] scenes)
        {
            var names = new string[scenes.Length];
            for (int i = 0; i < scenes.Length; i++) names[i] = scenes[i].sceneID + " · " + scenes[i].location.spot;
            return names;
        }
        static string Value(string json) => json.Substring(json.IndexOf(':') + 1, json.Length - json.IndexOf(':') - 2);
        static string Quote(string value) => Value(JsonUtility.ToJson(new StringBox { value = value }));
        public static string TempDraft(Scene scene, Draft draft)
        {
            var path = Path.Combine(Root, "build/collab/unity-scene.json");
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            var fields = new List<string> { "\"sceneID\":" + Quote(scene.sceneID) };
            if (scene.focusGroups != null && scene.focusGroups.Length > 0)
            {
                var focus = new List<string>();
                foreach (var group in scene.focusGroups)
                    focus.Add(Quote(group.castID) + ":" + Value(JsonUtility.ToJson(new LineBox { value = group.lines })));
                fields.Add("\"linesByFocus\":{" + String.Join(",", focus) + "}");
            }
            else fields.Add("\"lines\":" + Value(JsonUtility.ToJson(new LineBox { value = draft.lines })));
            if (scene.conclusionGroups != null && scene.conclusionGroups.Length > 0)
            {
                var conclusions = new List<string>();
                foreach (var group in scene.conclusionGroups)
                    conclusions.Add(Quote(group.castID) + ":{\"good\":" + Quote(group.good) + ",\"same\":" + Quote(group.same) + ",\"bad\":" + Quote(group.bad) + "}");
                fields.Add("\"conclusions\":{" + String.Join(",", conclusions) + "}");
            }
            if (draft.options != null)
            {
                fields.Add("\"prompt\":" + Quote(draft.prompt));
                fields.Add("\"options\":" + Value(JsonUtility.ToJson(new OptionBox { value = draft.options })));
            }
            File.WriteAllText(path, "{" + String.Join(",", fields) + "}\n");
            return path;
        }
        public static Texture2D LoadImage(string relative)
        {
            var path = Path.GetFullPath(Path.Combine(Root, relative));
            if (!path.StartsWith(Root + Path.DirectorySeparatorChar) || !File.Exists(path)) return null;
            var texture = new Texture2D(2, 2);
            texture.LoadImage(File.ReadAllBytes(path));
            return texture;
        }
    }

    public static class SelfTest
    {
        public static void Run()
        {
            var result = Bridge.List();
            bool ok = result.ok && result.scenes != null && result.scenes.Length == 30;
            if (ok)
                foreach (var scene in result.scenes)
                {
                    ok &= scene.background != null && File.Exists(Path.Combine(Bridge.Root, scene.background.path));
                    foreach (var cast in scene.presentCastIDs ?? new string[0])
                    {
                        var member = cast == "cast.01" ? "M01" : cast == "cast.04" ? "M04" : "M08";
                        ok &= File.Exists(Path.Combine(Bridge.Root, "renpy/phase3-year-runtime/game/images/portraits/" + member + "-portrait.png"));
                    }
                }
            UnityEngine.Debug.Log("MiyeonsiCollab SelfTest: " + (ok ? "PASS" : "FAIL") + ", scenes=" + (result.scenes == null ? 0 : result.scenes.Length));
            EditorApplication.Exit(ok ? 0 : 1);
        }
    }
}
