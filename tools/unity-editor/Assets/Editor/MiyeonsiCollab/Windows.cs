using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Networking;

namespace MiyeonsiCollab
{
    public abstract class CollabWindow : EditorWindow
    {
        protected Result data, last;
        protected int selected;
        protected Vector2 scroll;
        protected Scene Current => data?.scenes != null && data.scenes.Length > 0 ? data.scenes[Mathf.Clamp(selected, 0, data.scenes.Length - 1)] : null;
        protected virtual void OnEnable() { Reload(); }
        protected void Reload() { data = Bridge.List(); Repaint(); }
        protected bool Header()
        {
            if (GUILayout.Button("목록 다시 읽기")) Reload();
            if (data == null || !data.ok || data.scenes == null || data.scenes.Length == 0) { Bridge.ShowResult(data); return false; }
            selected = EditorGUILayout.Popup("장면", selected, Bridge.SceneNames(data.scenes));
            var scene = Current;
            EditorGUILayout.LabelField(scene.date + " " + scene.clock + " · " + scene.location.nameKo + " / " + scene.location.spot);
            return true;
        }
        protected void Footer() { Bridge.ShowResult(last); }
    }

    public class WritingWindow : CollabWindow
    {
        Draft draft;
        string draftID;
        [MenuItem("Window/Miyeonsi/대사")]
        public static void Open() => GetWindow<WritingWindow>("Miyeonsi/대사");
        void OnGUI()
        {
            if (!Header()) return;
            var scene = Current;
            if (draft == null || draftID != scene.sceneID)
            {
                draft = JsonUtility.FromJson<Draft>(JsonUtility.ToJson(scene.lines));
                draftID = scene.sceneID;
            }
            scroll = EditorGUILayout.BeginScrollView(scroll);
            DrawLines("본문", draft.lines);
            if (scene.focusGroups != null)
                foreach (var group in scene.focusGroups) DrawLines("초점 " + group.castID, group.lines);
            if (scene.conclusionGroups != null)
                foreach (var group in scene.conclusionGroups)
                {
                    EditorGUILayout.LabelField("마무리 " + group.castID, EditorStyles.boldLabel);
                    group.good = EditorGUILayout.TextField("좋음", group.good);
                    group.same = EditorGUILayout.TextField("보통", group.same);
                    group.bad = EditorGUILayout.TextField("나쁨", group.bad);
                }
            if (draft.options != null)
            {
                draft.prompt = EditorGUILayout.TextField("질문", draft.prompt);
                foreach (var option in draft.options)
                {
                    EditorGUILayout.LabelField("선택 " + option.key + " (열쇠 고정)", EditorStyles.boldLabel);
                    option.text = EditorGUILayout.TextArea(option.text, GUILayout.MinHeight(48));
                    DrawLines("반응", option.reactions);
                }
            }
            EditorGUILayout.EndScrollView();
            EditorGUILayout.BeginHorizontal();
            if (GUILayout.Button("저장하고 게임에서 보기"))
            {
                var path = Bridge.TempDraft(scene, draft);
                last = Bridge.Run("apply", "--part", "writing", "--scene", scene.sceneID, "--file", path);
                if (last.ok) Reload();
            }
            if (GUILayout.Button("검사만")) last = Bridge.Run("check", "--part", "writing", "--scene", scene.sceneID);
            EditorGUILayout.EndHorizontal();
            Footer();
        }
        void DrawLines(string title, Line[] lines)
        {
            if (lines == null) return;
            EditorGUILayout.LabelField(title, EditorStyles.boldLabel);
            foreach (var line in lines)
            {
                int index = Array.IndexOf(data.allowedSpeakers, line.speaker);
                line.speaker = data.allowedSpeakers[EditorGUILayout.Popup(Mathf.Max(0, index), data.allowedSpeakers)];
                line.text = EditorGUILayout.TextArea(line.text, GUILayout.MinHeight(55));
            }
        }
    }

    public class ArtWindow : CollabWindow
    {
        int bgIndex;
        string sceneID;
        Texture2D background;
        Texture2D[] portraits;
        [MenuItem("Window/Miyeonsi/장면 그림")]
        public static void Open() => GetWindow<ArtWindow>("Miyeonsi/장면 그림");
        void OnGUI()
        {
            if (!Header()) return;
            var scene = Current;
            if (sceneID != scene.sceneID)
            {
                sceneID = scene.sceneID;
                for (int i = 0; i < data.backgrounds.Length; i++)
                    if (data.backgrounds[i].backgroundID == scene.background.backgroundID) bgIndex = i;
                LoadPreview();
            }
            var names = Array.ConvertAll(data.backgrounds, b => b.labelKo + " · " + b.backgroundID);
            int choice = EditorGUILayout.Popup("배경", bgIndex, names);
            if (choice != bgIndex) { bgIndex = choice; LoadPreview(); }
            Rect frame = GUILayoutUtility.GetAspectRect(1600f / 900f, GUILayout.ExpandWidth(true));
            if (background != null) GUI.DrawTexture(frame, background, ScaleMode.StretchToFill);
            if (portraits != null)
                for (int i = 0; i < portraits.Length; i++)
                    if (portraits[i] != null)
                    {
                        float width = frame.width * 0.3375f, height = frame.height * 0.8f;
                        float center = (i + 1) * frame.width / (portraits.Length + 1);
                        GUI.DrawTexture(new Rect(frame.x + center - width / 2, frame.y + frame.height - height, width, height), portraits[i], ScaleMode.ScaleToFit);
                    }
            if (GUILayout.Button("저장하고 게임에서 보기"))
            {
                last = Bridge.Run("apply", "--part", "art", "--scene", scene.sceneID, "--bg", data.backgrounds[bgIndex].backgroundID);
                if (last.ok) Reload();
            }
            Footer();
        }
        void LoadPreview()
        {
            background = Bridge.LoadImage(data.backgrounds[bgIndex].path);
            var casts = Current.presentCastIDs ?? new string[0];
            portraits = new Texture2D[casts.Length];
            for (int i = 0; i < casts.Length; i++)
            {
                var member = casts[i] == "cast.01" ? "M01" : casts[i] == "cast.04" ? "M04" : "M08";
                portraits[i] = Bridge.LoadImage("renpy/phase3-year-runtime/game/images/portraits/" + member + "-portrait.png");
            }
        }
    }

    public class SoundWindow : CollabWindow
    {
        int bgm, ambience;
        float volume = 0.6f;
        string sceneID;
        GameObject player;
        UnityWebRequest request;
        [MenuItem("Window/Miyeonsi/소리")]
        public static void Open() => GetWindow<SoundWindow>("Miyeonsi/소리");
        void OnDisable() { Stop(); }
        void OnGUI()
        {
            if (!Header()) return;
            var scene = Current;
            var bgmNames = new string[data.audioAssets.Length + 2];
            bgmNames[0] = "유지"; bgmNames[1] = "중지";
            var ambNames = new string[data.audioAssets.Length + 1];
            ambNames[0] = "없음";
            for (int i = 0; i < data.audioAssets.Length; i++) { bgmNames[i + 2] = data.audioAssets[i].audioID; ambNames[i + 1] = data.audioAssets[i].audioID; }
            if (sceneID != scene.sceneID)
            {
                sceneID = scene.sceneID;
                bgm = scene.bgmSelection == "stop" ? 1 : 0;
                ambience = 0;
                for (int i = 0; i < data.audioAssets.Length; i++)
                {
                    if (scene.bgmSelection == data.audioAssets[i].audioID) bgm = i + 2;
                    if (scene.ambienceSelection == data.audioAssets[i].audioID) ambience = i + 1;
                }
                volume = scene.volume;
            }
            bgm = EditorGUILayout.Popup("BGM", bgm, bgmNames);
            ambience = EditorGUILayout.Popup("환경음", ambience, ambNames);
            volume = EditorGUILayout.Slider("음량", volume, 0, 1);
            EditorGUILayout.BeginHorizontal();
            if (GUILayout.Button("듣기")) StartAudio(bgm >= 2 ? bgm - 2 : ambience >= 1 ? ambience - 1 : -1);
            if (GUILayout.Button("정지")) Stop();
            EditorGUILayout.EndHorizontal();
            if (GUILayout.Button("저장하고 게임에서 보기"))
            {
                last = Bridge.Run("apply", "--part", "sound", "--scene", scene.sceneID,
                    "--bgm", bgm == 0 ? "keep" : bgm == 1 ? "stop" : data.audioAssets[bgm - 2].audioID,
                    "--ambience", ambience == 0 ? "none" : data.audioAssets[ambience - 1].audioID,
                    "--volume", volume.ToString(System.Globalization.CultureInfo.InvariantCulture));
                if (last.ok) Reload();
            }
            Footer();
        }
        void StartAudio(int index)
        {
            Stop();
            if (index < 0) return;
            var path = Path.Combine(Bridge.Root, data.audioAssets[index].path);
            request = UnityWebRequestMultimedia.GetAudioClip(new Uri(path).AbsoluteUri, AudioType.OGGVORBIS);
            request.SendWebRequest();
            EditorApplication.update += Poll;
        }
        void Poll()
        {
            if (request == null || !request.isDone) return;
            EditorApplication.update -= Poll;
            if (request.result == UnityWebRequest.Result.Success)
            {
                player = new GameObject("MiyeonsiAudioPreview");
                player.hideFlags = HideFlags.HideAndDontSave;
                var source = player.AddComponent<AudioSource>();
                source.clip = DownloadHandlerAudioClip.GetContent(request);
                source.volume = volume; source.loop = true; source.Play();
            }
            request.Dispose(); request = null;
        }
        void Stop()
        {
            EditorApplication.update -= Poll;
            if (request != null) { request.Abort(); request.Dispose(); request = null; }
            if (player != null) DestroyImmediate(player);
        }
    }

    public class PreviewWindow : CollabWindow
    {
        readonly float[] affection = new float[3];
        string sceneID;
        bool walkMemory, concertMemory;
        int walkCast, concertCast;
        [MenuItem("Window/Miyeonsi/게임 미리보기")]
        public static void Open() => GetWindow<PreviewWindow>("Miyeonsi/게임 미리보기");
        void OnGUI()
        {
            if (!Header()) return;
            var casts = Current.presentCastIDs ?? new string[0];
            if (sceneID != Current.sceneID)
            {
                sceneID = Current.sceneID;
                for (int i = 0; i < casts.Length && i < affection.Length; i++)
                    affection[i] = Current.defaultAffection != null && i < Current.defaultAffection.Length ? Current.defaultAffection[i] : 0;
            }
            for (int i = 0; i < casts.Length && i < affection.Length; i++) affection[i] = EditorGUILayout.Slider(casts[i], affection[i], 0, 100);
            var memoryCasts = new[] { "새얀 (cast.01)", "루아 (cast.04)", "나츠 (cast.08)" };
            walkMemory = EditorGUILayout.Toggle("3월 함께 걸음", walkMemory);
            if (walkMemory) walkCast = EditorGUILayout.Popup("상대", walkCast, memoryCasts);
            concertMemory = EditorGUILayout.Toggle("5월 공연 옆자리", concertMemory);
            if (concertMemory) concertCast = EditorGUILayout.Popup("상대", concertCast, memoryCasts);
            if (GUILayout.Button("게임에서 보기"))
            {
                var values = new System.Collections.Generic.List<string>();
                for (int i = 0; i < casts.Length && i < affection.Length; i++) values.Add(casts[i] + "=" + Mathf.RoundToInt(affection[i]));
                var memories = new System.Collections.Generic.List<string>();
                var ids = new[] { "cast.01", "cast.04", "cast.08" };
                if (walkMemory) memories.Add("mem.m03_walk=" + ids[walkCast]);
                if (concertMemory) memories.Add("mem.m05_concert=" + ids[concertCast]);
                last = Bridge.Run("play", "--scene", Current.sceneID, "--affection", String.Join(",", values), "--memory", String.Join(",", memories));
            }
            Footer();
        }
    }
}
